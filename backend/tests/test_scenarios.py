"""The official scenarios. The LLM and retriever are faked; data is temporary."""
import uuid, shutil, pytest, config
from agent import nodes
from agent.graph import graph
from agent.llm import Details, Grade
from tools import ticket_tool
from utils import file_loader

HEAD = "ticket_id,employee_id,location,issue,priority,created_at,service,status,attempted_steps,outage_ref,issue_key\n"

@pytest.fixture
def env(tmp_path, monkeypatch):
    for f in ("services.json", "escalation_rules.json", "incidents.csv"):
        shutil.copy(config.DATA / f, tmp_path)
    (tmp_path / "tickets.csv").write_text(HEAD)
    (tmp_path / "outages.csv").write_text("outage_ref,location,service,status,update_text,last_updated\n"
        "OUT-1,Chennai,Wi-Fi,Active,Controller fault,2026-10-15 11:20\n")
    monkeypatch.setattr(file_loader, "DATA", tmp_path)
    monkeypatch.setattr(ticket_tool, "DATA", tmp_path)
    flags = {"relevant": True, "calls": 0}
    def ask(schema, prompt):
        if schema is Grade: return Grade(relevant=flags["relevant"])
        msg = prompt.split("instructions): ")[-1]
        return Details(location=next((c for c in ("Chennai", "Pune", "Delhi") if c in msg), ""), symptom=msg)
    class Retriever:
        def invoke(self, args):
            flags["calls"] += 1
            return [{"id": "PRN-001", "page": 6, "symptom": "x",
                     "steps": [{"id": f"PRN-001-S{i}", "text": "step"} for i in range(1, 5)]}]
    monkeypatch.setattr(nodes, "ask", ask)
    monkeypatch.setattr(nodes, "retrieve_tool", Retriever())
    return flags

def chat():
    cfg = {"configurable": {"thread_id": str(uuid.uuid4())}}
    return lambda m: graph.invoke({"message": m}, cfg)

START = "Printer not printing in Pune, Windows, E1042"

def test_active_outage(env):
    s = chat()("Wi-Fi down in Chennai")
    assert "Controller fault" in s["reply"] and env["calls"] == 0

def test_missing_location(env):
    s = chat()("My Wi-Fi is down")
    assert "city" in s["reply"] and "outage_status" not in s

def test_unknown_status(env):
    assert chat()("Printer not printing in Delhi, Windows")["outage_status"] == "Unknown"

def test_irrelevant_retrieval(env):
    env["relevant"] = False
    s = chat()(START)
    assert env["calls"] == 3 and "no matching" in s["reply"]

def test_rewrite_succeeds_on_retry(env, monkeypatch):
    fake = nodes.ask
    def ask(schema, prompt):
        if schema is Grade:
            return Grade(relevant=env["calls"] >= 2)
        if prompt.startswith("Reword"):
            return Details(symptom="paper feed blocked")
        return fake(schema, prompt)
    monkeypatch.setattr(nodes, "ask", ask)
    s = chat()(START)
    assert env["calls"] == 2 and s["query_rewrite_count"] == 1
    assert s["query"] == "paper feed blocked" and s["current_step"]["id"] == "PRN-001-S1"

def test_unresolved_then_repeat(env):
    say = chat()
    say(START)
    for _ in range(3): s = say("it is not fixed")
    first = s["ticket_id"]
    assert first in say("raise a ticket again")["reply"]
