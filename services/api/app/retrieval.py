import chromadb

from .config import settings
from .embedder import get_embedder


def search(question: str, top_k: int) -> list[dict]:
    """Находит ближайшие к вопросу фрагменты корпуса."""
    client = chromadb.HttpClient(host=settings.chroma_host, port=settings.chroma_port)
    collection = client.get_collection(settings.chroma_collection)
    vector = get_embedder(settings.embedding_model).encode_query(question)
    result = collection.query(query_embeddings=[vector], n_results=top_k)
    fragments = []
    for text, meta, distance in zip(result["documents"][0], result["metadatas"][0], result["distances"][0]):
        fragments.append({"text": text, "file": meta["source"], "heading": meta["heading"], "score": 1 - distance})
    return fragments
