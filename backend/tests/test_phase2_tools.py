from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import shutil, pytest, config
from tools import outage_tool, ticket_tool, incident_tool
from utils import escalation, file_loader

NOW = datetime(2026, 10, 15, 12, 0)
HEAD = "outage_ref,location,service,status,update_text,last_updated\n"

@pytest.fixture
def data(tmp_path, monkeypatch):
    for f in ("services.json", "incidents.csv"):
        shutil.copy(config.DATA / f, tmp_path)
    (tmp_path / "tickets.csv").write_text("ticket_id,employee_id,location,issue,priority,created_at,service,status,attempted_steps,outage_ref,issue_key\n")
    monkeypatch.setattr(file_loader, "DATA", tmp_path)
    monkeypatch.setattr(ticket_tool, "DATA", tmp_path)
    return tmp_path

# rows, expected status, expected stale flag
@pytest.mark.parametrize("rows,status,stale", [
    ("O1,Pune,Email,Resolved,x,2026-10-15 11:00", "Resolved", False),
    ("O1,Pune,Email,Active,x,2026-10-14 09:00", "Active", True),
    ("O1,Pune,Email,Resolved,x,2026-10-14 09:00", "Resolved", True),
    ("O1,Pune,Printer,Active,x,2026-10-15 11:00", "Unknown", False),
    ("O1,Pune,Email,Resolved,x,2026-10-15 11:00\nO1,Pune,Email,Active,y,2026-10-15 11:00", "Active", False),
    ("O1,Pune,Email,Active,x,bad-time", "Active", False),
    ("", "Unknown", False)])
def test_outage_cases(data, rows, status, stale):
    (data / "outages.csv").write_text(HEAD + rows)
    r = outage_tool.check_network_status(" pune ", "mail", now=NOW)
    assert (r["status"], r["stale"]) == (status, stale)
    if "\n" in rows:
        assert any("conflict" in w.lower() for w in r["warnings"])

def test_missing_outage_file(data):
    r = outage_tool.check_network_status("Pune", "Email")
    assert r["status"] == "Unknown" and "could not be read" in r["warnings"][0]

def test_history_hides_employee(data):
    rows = incident_tool.search_incident_history("Wi-Fi", "Chennai", "no internet")
    assert 0 < len(rows) <= 3 and "employee_id" not in rows[0]

def make(emp="E1042"):
    return ticket_tool.create_ticket(emp, "Pune", "=cmd", "Medium", service="Printer")

def test_invalid_employee(data):
    with pytest.raises(ValueError): make("123")

def test_duplicate_closed_and_formula(data):
    a, b = make(), make()
    assert b["existed"] and a["ticket_id"] == b["ticket_id"] and a["issue"] == "'=cmd"
    f = data / "tickets.csv"
    f.write_text(f.read_text().replace(",Open,", ",Closed,"))
    assert not make()["existed"]

def test_simultaneous(data):
    with ThreadPoolExecutor(8) as pool:
        assert len({t["ticket_id"] for t in pool.map(lambda _: make(), range(8))}) == 1

def test_failed_save(data, monkeypatch):
    def boom(*a): raise OSError
    monkeypatch.setattr(ticket_tool.os, "replace", boom)
    with pytest.raises(OSError): make()

def test_phishing_rule():
    assert escalation.pick_rule("Email", "phishing mail")["escalate_after_attempts"] == 0
