"""Hybrid RAG index & search combining ChromaDB dense vectors and BM25 via RRF."""

import hashlib
import re
from functools import lru_cache
from rank_bm25 import BM25Okapi

from config import DATA, ROOT
from rag.chunking import make_chunks
from rag.embeddings import embedding_function
from rag.pdf_loader import load_sections


def _tokenize(text: str) -> list[str]:
    """Tokenize alphanumeric terms and dotted codes (e.g. 5.2.2) for BM25."""
    return re.findall(r"[a-z0-9]+(?:\.[a-z0-9]+)*", text.lower())


@lru_cache
def index():
    """Build or load the persistent Chroma collection keyed by the guide PDF SHA-256."""
    import chromadb

    sections = {section["id"]: section for section in load_sections()}
    version = hashlib.sha256((DATA / "it_guide.pdf").read_bytes()).hexdigest()[:16]
    client = chromadb.PersistentClient(str(ROOT / "chroma"))
    collection = client.get_or_create_collection(
        f"guide-{version}",
        embedding_function=embedding_function(),
    )

    chunks = make_chunks(sections.values())
    if collection.count() != len(chunks):
        collection.upsert(
            ids=[chunk["chunk_id"] for chunk in chunks],
            documents=[chunk["text"] for chunk in chunks],
            metadatas=[chunk["meta"] for chunk in chunks],
        )
    return sections, collection


def search(query: str, service: str, os_name: str | None = None, k: int = 4) -> list[dict]:
    """Retrieve top-k guide sections using Reciprocal Rank Fusion over vector + BM25 rankings."""
    sections, collection = index()
    candidate_ids = [
        sec_id
        for sec_id, section in sections.items()
        if section["service"] == service and (not os_name or section["os"] in ("Any", os_name))
    ]
    if not candidate_ids:
        return []

    vector_hits = collection.query(
        query_texts=[query],
        n_results=10,
        where={"id": {"$in": candidate_ids}},
    )["ids"][0]
    dense_rank = list(dict.fromkeys(chunk_id.split("#")[0] for chunk_id in vector_hits))

    bm25 = BM25Okapi([_tokenize(sections[sec_id]["text"]) for sec_id in candidate_ids])
    scores = bm25.get_scores(_tokenize(query))
    sparse_rank = [sec_id for _, sec_id in sorted(zip(scores, candidate_ids), reverse=True)][:10]

    rrf_scores = {}
    for ranking in (dense_rank, sparse_rank):
        for rank, sec_id in enumerate(ranking, 1):
            rrf_scores[sec_id] = rrf_scores.get(sec_id, 0) + 1 / (60 + rank)

    top_ids = sorted(rrf_scores, key=rrf_scores.get, reverse=True)[:k]
    return [sections[sec_id] for sec_id in top_ids]
