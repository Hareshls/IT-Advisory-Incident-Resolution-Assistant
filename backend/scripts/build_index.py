"""Pre-build the ChromaDB vector index from data/it_guide.pdf."""

from rag.hybrid_search import index

sections, collection = index()
print(f"{len(sections)} sections, {collection.count()} chunks indexed")
