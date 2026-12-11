"""Extracts structured troubleshooting sections and step IDs from data/it_guide.pdf."""

import re
import pymupdf

from config import DATA


def load_sections() -> list[dict]:
    """Parse each guide section from it_guide.pdf along with its page number and step list."""
    full_text = ""
    page_offsets = []
    with pymupdf.open(DATA / "it_guide.pdf") as doc:
        for page_num, page in enumerate(doc, 1):
            page_offsets.append((len(full_text), page_num))
            cleaned = re.sub(
                r"IT Troubleshooting Guide - synthetic.*\n?(Page \d+\n?)?",
                "",
                page.get_text(),
            )
            full_text += cleaned

    markers = list(re.finditer(r"Section ID:\s*([A-Z]+-\d+)", full_text))
    sections = []

    for idx, match in enumerate(markers):
        end = markers[idx + 1].start() if idx + 1 < len(markers) else len(full_text)
        body = full_text[match.start():end]
        body = re.split(r"\n[A-Z]+-\d{3} - |\n[\w -]+ problems\n", body)[0]

        def field(name: str) -> str:
            found = re.search(name + r":\s*(.*)", body)
            return found[1].strip() if found else ""

        steps = re.findall(
            r"([A-Z]+-\d+-S\d+):\s*(.*?)(?=\n[A-Z]+-\d+-S\d+:|\nExpected Result)",
            body,
            re.S,
        )
        page_num = [page for pos, page in page_offsets if pos <= match.start()][-1]
        sections.append(
            {
                "id": match[1],
                "service": field("Service"),
                "os": field("Operating System"),
                "symptom": field("Symptom"),
                "text": body,
                "error_codes": field("Error Codes"),
                "source": "it_guide.pdf",
                "page": page_num,
                "steps": [{"id": step_id, "text": " ".join(text.split())} for step_id, text in steps],
            }
        )

    return sections
