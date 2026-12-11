"""Append custom sections from data/new_sections.json onto data/source/it_guide.pdf -> data/it_guide.pdf."""

import io
import json
from xml.sax.saxutils import escape

import pymupdf
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate

from config import DATA


def build(data=DATA):
    """Render new_sections.json into PDF pages and append them to the base troubleshooting guide."""
    sections = json.loads((data / "new_sections.json").read_text(encoding="utf-8"))
    style = getSampleStyleSheet()["Normal"]
    flow = []
    buffer = io.BytesIO()

    for sec in sections:
        lines = [
            f"Section ID: {sec['id']}",
            f"Service: {sec['service']}",
            f"Symptom: {sec['symptom']}",
            f"Operating System: {sec.get('os', 'Any')}",
            f"Error Codes: {sec.get('error_codes', 'None')}",
            f"Possible Checks: {sec['checks']}",
            "Troubleshooting Steps:",
            *[f"{sec['id']}-S{num}: {text}" for num, text in enumerate(sec["steps"], 1)],
            f"Expected Result: {sec['expected']}",
            f"If It Fails: {sec['if_fails']}",
            f"Warnings: {sec['warnings']}",
        ]
        flow += [Paragraph(escape(line), style) for line in lines] + [PageBreak()]

    SimpleDocTemplate(buffer).build(flow)
    with pymupdf.open(data / "source" / "it_guide.pdf") as guide:
        with pymupdf.open("pdf", buffer.getvalue()) as extra_pages:
            guide.insert_pdf(extra_pages)
        guide.save(data / "it_guide.pdf")


if __name__ == "__main__":
    build()
    print("Guide rebuilt")
