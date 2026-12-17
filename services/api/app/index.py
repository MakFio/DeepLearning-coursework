import hashlib
from pathlib import Path

import chromadb

from .config import settings
from .corpus import Chunk, load_corpus
from .embedder import get_embedder

CORPUS_ROOT = "/corpus/datasphere"


def chunk_id(chunk: Chunk) -> str:
    """Устойчивый идентификатор фрагмента для повторной индексации."""
    key = f"{chunk.source}|{chunk.heading}|{chunk.text}"
    return hashlib.sha1(key.encode("utf-8")).hexdigest()


def build_index(batch_size: int = 32) -> int:
    """Считает эмбеддинги корпуса и складывает их в ChromaDB."""
    client = chromadb.HttpClient(host=settings.chroma_host, port=settings.chroma_port)
    collection = client.get_or_create_collection(settings.chroma_collection)
    chunks = load_corpus(Path(CORPUS_ROOT), settings.chunk_words)
    embedder = get_embedder(settings.embedding_model)
    for start in range(0, len(chunks), batch_size):
        part = chunks[start : start + batch_size]
        documents = [f"{chunk.heading}\n{chunk.text}" for chunk in part]
        collection.upsert(
            ids=[chunk_id(chunk) for chunk in part],
            documents=documents,
            metadatas=[{"source": chunk.source, "heading": chunk.heading} for chunk in part],
            embeddings=embedder.encode_passages(documents),
        )
    return len(chunks)


def ensure_index() -> int:
    """Собирает индекс при пустой коллекции и возвращает число фрагментов."""
    client = chromadb.HttpClient(host=settings.chroma_host, port=settings.chroma_port)
    collection = client.get_or_create_collection(settings.chroma_collection)
    count = collection.count()
    if count:  # индекс уже собран при прошлом запуске
        return count
    return build_index()
