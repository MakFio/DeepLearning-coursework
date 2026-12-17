from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Настройки сервиса инференса из переменных окружения."""

    llm_model: str = "qwen3:1.7b"
    ollama_base_url: str = "http://ollama:11434"
    embedding_model: str = "intfloat/multilingual-e5-small"
    top_k: int = 5
    chunk_words: int = 120
    verify_enabled: bool = True
    sqlite_path: str = "/data/app.db"
    chroma_host: str = "chroma"
    chroma_port: int = 8000
    chroma_collection: str = "datasphere_concepts"
    mlflow_tracking_uri: str = "http://mlflow:5000"
    mlflow_experiment: str = "coursework-rag"


settings = Settings()
