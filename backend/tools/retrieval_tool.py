"""Guide retrieval tool querying the hybrid RAG index with optional error-code filtering."""

from rag.hybrid_search import search


def retrieve_troubleshooting_steps(
    service: str,
    symptom: str,
    operating_system=None,
    error_code=None,
) -> list[dict]:
    """Return matching guide sections annotated with source citations."""
    found = search(symptom, service, operating_system)
    if error_code:
        found = [sec for sec in found if error_code.lower() in sec["text"].lower()] or found
    return [{**sec, "source": f"it_guide.pdf, {sec['id']}, page {sec['page']}"} for sec in found]
