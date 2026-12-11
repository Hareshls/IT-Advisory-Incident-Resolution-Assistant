"""Splits troubleshooting guide sections into indexable chunks while preserving metadata."""

from langchain_text_splitters import RecursiveCharacterTextSplitter


def make_chunks(sections, size: int = 1000, overlap: int = 100) -> list[dict]:
    """Keep one chunk per section unless the section text exceeds `size`."""
    splitter = RecursiveCharacterTextSplitter(chunk_size=size, chunk_overlap=overlap)
    chunks = []
    meta_keys = ("id", "service", "os", "symptom", "error_codes", "source", "page")

    for section in sections:
        meta = {key: section[key] for key in meta_keys}
        parts = [section["text"]] if len(section["text"]) <= size else splitter.split_text(section["text"])
        for index, part in enumerate(parts):
            chunks.append({"chunk_id": f"{section['id']}#{index}", "text": part, "meta": meta})

    return chunks
