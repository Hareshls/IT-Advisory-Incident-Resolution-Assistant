"""Helpers for loading CSV, JSON, and document data files from backend/data/."""

import json
import pandas as pd

from config import DATA


def read_json(name: str, default):
    """Read a JSON file under DATA, returning `default` if missing or invalid."""
    try:
        return json.loads((DATA / name).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def read_csv(name: str) -> pd.DataFrame:
    """Read a CSV file under DATA as strings with empty cells normalized to ''."""
    return pd.read_csv(DATA / name, dtype=str).fillna("")


def services() -> list[dict]:
    """Return configured IT services and their recognition aliases from services.json."""
    return read_json("services.json", {"services": []})["services"]


def load_any(path) -> object:
    """Generic file loader supporting CSV, XLSX, JSON, PDF, and DOCX inputs."""
    path_str = str(path)
    kind = path_str.rsplit(".", 1)[-1].lower()
    if kind == "csv":
        return pd.read_csv(path_str, dtype=str).fillna("").to_dict("records")
    if kind == "xlsx":
        return pd.read_excel(path_str, dtype=str).fillna("").to_dict("records")
    if kind == "json":
        with open(path_str, encoding="utf-8") as handle:
            return json.load(handle)
    if kind == "pdf":
        import pymupdf

        with pymupdf.open(path_str) as doc:
            return "\n".join(page.get_text() for page in doc)
    if kind == "docx":
        from docx import Document

        return "\n".join(p.text for p in Document(path_str).paragraphs)
    raise ValueError(f"Unsupported file type: {kind}")
