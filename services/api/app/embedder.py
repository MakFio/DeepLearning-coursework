from sentence_transformers import SentenceTransformer

_cached: "Embedder | None" = None


class Embedder:
    """Модель эмбеддингов с префиксами e5 для запросов и фрагментов."""

    def __init__(self, model_name: str):
        self.model = SentenceTransformer(model_name)

    def encode_passages(self, texts: list[str]) -> list[list[float]]:
        """Векторы фрагментов корпуса."""
        vectors = self.model.encode(["passage: " + text for text in texts], normalize_embeddings=True, show_progress_bar=False)
        return vectors.tolist()

    def encode_query(self, text: str) -> list[float]:
        """Вектор вопроса."""
        vector = self.model.encode(["query: " + text], normalize_embeddings=True, show_progress_bar=False)
        return vector[0].tolist()


def get_embedder(model_name: str) -> Embedder:
    """Возвращает общий экземпляр модели, чтобы не загружать её на каждый запрос."""
    global _cached
    if _cached is None:
        _cached = Embedder(model_name)
    return _cached
