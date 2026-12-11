import json
import shutil
import config
from fastapi.testclient import TestClient
import main
from agent import nodes
from rag import pdf_loader
from scripts.build_guide import build
from utils import file_loader, escalation
from tests.test_scenarios import env, chat, START

api = TestClient(main.app)
send = lambda m, t="api-test": api.post("/api/chat", json={"thread_id": t, "message": m})

def test_invalid_input_and_expired_session():
    assert send("").status_code == 422 and send("x" * 2001).status_code == 422
    assert api.get("/api/threads/none").status_code == 404

def test_secret_is_redacted(env):
    r = send("my password abc123, printer problem", "secret").json()
    assert "Never share" in r["reply"] and "abc123" not in json.dumps(r)

def test_chat_stream(env):
    with api.stream("POST", "/api/chat/stream", json={"thread_id": "stream-test", "message": START}) as r:
        assert r.status_code == 200 and "text/event-stream" in r.headers["content-type"]
        events = [json.loads(line[5:].strip()) for line in r.iter_lines() if line.startswith("data:")]
    tokens = "".join(e["text"] for e in events if e["type"] == "token")
    done = [e["data"] for e in events if e["type"] == "done"][0]
    assert any(e["type"] == "status" for e in events)
    assert tokens == done["reply"] and done["outage"]["status"] == "Unknown"

def test_llm_failure(env, monkeypatch):
    def down(*a): raise ValueError("Unexpected LLM response")
    monkeypatch.setattr(nodes, "ask", down)
    assert send("hi", "down").status_code == 503

def test_missing_employee_and_duplicate_across_threads(env):
    assert "employee ID" in chat()("raise a ticket, printer in Pune")["reply"]
    a, b = (chat()("raise a ticket, printer in Pune E1042") for _ in range(2))
    assert a["ticket_id"] == b["ticket_id"]

def test_step_tried_before(env, monkeypatch):
    fake = nodes.ask
    def ask(schema, prompt):
        out = fake(schema, prompt)
        if hasattr(out, "tried_steps"): out.tried_steps = "restarted"
        elif "already tried" in prompt: out.relevant = "restarted" in prompt
        return out
    monkeypatch.setattr(nodes, "ask", ask)
    assert chat()(START)["attempt_count"] >= 3

def test_retrieval_failure(env, monkeypatch):
    class Broken:
        def invoke(self, a): raise RuntimeError
    monkeypatch.setattr(nodes, "retrieve_tool", Broken())
    assert "cannot read the guide" in chat()(START)["reply"]

def test_unsupported_service(env, monkeypatch):
    class Empty:
        def invoke(self, a): return []
    monkeypatch.setattr(nodes, "retrieve_tool", Empty())
    assert "no matching" in chat()(START)["reply"]

def test_invalid_rules_json(tmp_path, monkeypatch):
    (tmp_path / "escalation_rules.json").write_text("{bad")
    monkeypatch.setattr(file_loader, "DATA", tmp_path)
    assert escalation.pick_rule("Printer", "jam")["escalate_after_attempts"] == 3

def test_new_service_from_data(tmp_path, monkeypatch):
    (tmp_path / "source").mkdir()
    shutil.copy(config.DATA / "it_guide.pdf", tmp_path / "source")
    (tmp_path / "new_sections.json").write_text(json.dumps([{"id": "SCN-001", "service": "Scanner",
        "symptom": "Not scanning", "checks": "Power?", "steps": ["Restart it."], "expected": "Scans",
        "if_fails": "Ticket", "warnings": "None"}]))
    build(tmp_path)
    monkeypatch.setattr(pdf_loader, "DATA", tmp_path)
    assert any(s["service"] == "Scanner" and s["steps"] for s in pdf_loader.load_sections())

def test_loader_formats(tmp_path):
    import pandas as pd
    import pymupdf
    from docx import Document
    pd.DataFrame([{"a": "1"}]).to_csv(tmp_path / "a.csv", index=False)
    pd.DataFrame([{"a": "1"}]).to_excel(tmp_path / "a.xlsx", index=False)
    (tmp_path / "a.json").write_text('{"a": "1"}')
    d = Document(); d.add_paragraph("hello"); d.save(tmp_path / "a.docx")
    p = pymupdf.open(); p.new_page().insert_text((72, 72), "hello"); p.save(tmp_path / "a.pdf")
    for f in ("a.csv", "a.xlsx", "a.json", "a.docx", "a.pdf"):
        assert file_loader.load_any(tmp_path / f)
