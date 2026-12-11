from rag import hybrid_search
from rag.pdf_loader import load_sections
from rag.chunking import make_chunks
from rag.grading import passes_rules

SECTIONS = {s["id"]: s for s in load_sections()}

class FakeVectors:  # stands in for ChromaDB
    def query(self, where, **_): return {"ids": [[i + "#0" for i in where["id"]["$in"]]]}

def test_guide_and_chunks():
    assert len(SECTIONS) == 34 and all(s["steps"] for s in SECTIONS.values())
    assert len(make_chunks(SECTIONS.values(), size=300, overlap=30)) > 34

def test_os_filter_and_error_code(monkeypatch):
    monkeypatch.setattr(hybrid_search, "index", lambda: (SECTIONS, FakeVectors()))
    found = hybrid_search.search("0x800CCC0E", "Email", "Windows")
    assert "EML-006" in [s["id"] for s in found] and all(s["os"] != "macOS" for s in found)
    assert hybrid_search.search("x", "Scanner") == []

def test_rule_grading():
    state = {"service": "Printer", "operating_system": "Windows"}
    assert not passes_rules(SECTIONS["WIFI-001"], state)
    assert not passes_rules(SECTIONS["PRN-002"], state)
