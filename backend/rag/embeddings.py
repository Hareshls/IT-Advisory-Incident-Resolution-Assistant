"""Local sentence-transformers embedding function used by ChromaDB."""


def embedding_function():
    """Return the MiniLM embedding function for vector similarity search."""
    from chromadb.utils import embedding_functions

    return embedding_functions.SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
