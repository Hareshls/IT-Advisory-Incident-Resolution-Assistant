"""FastAPI entry point exposing chat, streaming chat, thread restore, and health endpoints."""

import json
import time
from urllib.request import urlopen

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from agent.graph import graph
from agent.guardrails import redact
from config import DATA, MODEL, OLLAMA_URL

app = FastAPI(title="IT Incident Advisory API")

# Allow the local Vite React dev server to call the API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Status labels shown while LangGraph nodes execute before a reply is ready.
NEXT_STAGE_STATUS = {
    "understand": "Checking safety and outages…",
    "safety": "Checking required details…",
    "missing": "Checking recorded outages…",
    "check_outage": "Looking up history and IT guide…",
    "escalate": "Preparing troubleshooting or ticket…",
    "details": "Looking up past incidents…",
    "history": "Searching IT guide…",
    "retrieve": "Matching guide instructions…",
    "grade": "Evaluating troubleshooting steps…",
    "rewrite": "Searching IT guide again…",
    "recommend": "Creating support ticket…",
}


class Chat(BaseModel):
    """Incoming chat request payload validated by FastAPI."""
    thread_id: str = Field(min_length=1, max_length=64)
    message: str = Field(min_length=1, max_length=2000)


def view(state: dict) -> dict:
    """Project internal LangGraph state into the JSON structure expected by the UI."""
    outage = None
    if state.get("outage_status"):
        outage = {
            "status": state["outage_status"],
            "reference": state["outage_reference"],
            "update": state["outage_update"],
            "last_updated": state["outage_last_updated"],
            "warnings": state["outage_warnings"],
        }

    ticket = None
    if state.get("ticket_id"):
        ticket = {
            "ticket_id": state["ticket_id"],
            "status": state["ticket_status"],
            "priority": state["priority"],
        }

    return {
        "reply": state.get("reply"),
        "location": state.get("location"),
        "service": state.get("service"),
        "outage": outage,
        "current_step": state.get("current_step"),
        "attempted": state.get("attempted_steps"),
        "ticket": ticket,
        "history": state.get("incident_history"),
        "messages": state.get("messages"),
    }


def _sse(payload: dict) -> str:
    """Format a dictionary as one Server-Sent Events data frame."""
    return f"data: {json.dumps(payload)}\n\n"


def _iter_reply_chunks(text: str):
    """Split a reply into word-preserving chunks for smooth progressive UI rendering."""
    words = text.splitlines(keepends=True)
    for line in words:
        parts = line.split(" ")
        for idx, word in enumerate(parts):
            yield word + (" " if idx < len(parts) - 1 else "")


@app.post("/api/chat")
def chat(payload: Chat):
    """Redact any secrets, invoke the LangGraph workflow for this thread, and return UI state."""
    clean_text, had_secret = redact(payload.message.strip())
    try:
        state = graph.invoke(
            {"message": clean_text},
            {"configurable": {"thread_id": payload.thread_id}},
        )
    except Exception as exc:
        raise HTTPException(
            503,
            f"The assistant is unavailable. Check that Ollama is running. ({type(exc).__name__})",
        )

    out = view(state)
    if had_secret:
        out["reply"] = "Never share passwords or codes. I removed it.\n" + out["reply"]
    return out


@app.post("/api/chat/stream")
def chat_stream(payload: Chat):
    """Stream node progress, progressive reply tokens, and final UI state over SSE."""
    clean_text, had_secret = redact(payload.message.strip())
    cfg = {"configurable": {"thread_id": payload.thread_id}}

    def event_stream():
        yield _sse({"type": "status", "text": "Understanding your issue…"})
        try:
            for update in graph.stream({"message": clean_text}, cfg, stream_mode="updates"):
                for node_name, node_out in update.items():
                    if isinstance(node_out, dict) and node_out.get("reply"):
                        continue
                    if label := NEXT_STAGE_STATUS.get(node_name):
                        yield _sse({"type": "status", "text": label})

            final_state = graph.get_state(cfg).values
            out = view(final_state)
            if had_secret:
                out["reply"] = "Never share passwords or codes. I removed it.\n" + (out["reply"] or "")

            for chunk in _iter_reply_chunks(out["reply"] or ""):
                yield _sse({"type": "token", "text": chunk})
                time.sleep(0.018)

            yield _sse({"type": "done", "data": out})
        except Exception as exc:
            yield _sse(
                {
                    "type": "error",
                    "detail": f"The assistant is unavailable. Check that Ollama is running. ({type(exc).__name__})",
                }
            )

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.get("/api/threads/{thread_id}")
def thread(thread_id: str):
    """Restore an existing conversation thread from LangGraph's in-memory checkpointer."""
    state = graph.get_state({"configurable": {"thread_id": thread_id}}).values
    if not state:
        raise HTTPException(404, "Session expired")
    return view(state)


@app.get("/api/health")
def health():
    """Check that required data files exist and the configured Ollama model is available."""
    required_files = ("outages.csv", "tickets.csv", "it_guide.pdf", "services.json")
    files_ok = all((DATA / name).exists() for name in required_files)

    try:
        with urlopen(OLLAMA_URL + "/api/tags", timeout=3) as response:
            models = json.load(response)["models"]
            model_ok = any(m["name"] == MODEL for m in models)
    except Exception:
        model_ok = False

    return {"ok": files_ok and model_ok, "data_files": files_ok, "model_ready": model_ok}
