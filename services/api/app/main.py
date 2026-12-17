import json
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI
from pydantic import BaseModel

from . import storage, verify
from .config import settings
from .index import build_index, ensure_index
from .llm import OllamaClient
from .prompt import SYSTEM, build_user_message
from .retrieval import search


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Собирает индекс корпуса, если коллекция пуста, при первом запуске."""
    ensure_index()
    yield


app = FastAPI(title="RAG inference service", version="0.1.0", lifespan=lifespan)


class AskRequest(BaseModel):
    """Вопрос пользователя и выбранная модель."""

    question: str
    model: str | None = None


@app.get("/health")
def health() -> dict[str, str]:
    """Проверка доступности сервиса."""
    return {"status": "ok", "model": settings.llm_model}


@app.post("/index")
def index() -> dict[str, int]:
    """Собирает индекс корпуса в ChromaDB."""
    return {"chunks": build_index()}


@app.get("/stats")
def stats() -> dict:
    """Возвращает сводные метрики по журналу запросов."""
    return storage.stats()


@app.post("/ask")
def ask(request: AskRequest) -> dict:
    """Отвечает на вопрос по корпусу, проверяет ответ и пишет запрос в журнал."""
    started = time.perf_counter()
    llm = OllamaClient(settings.ollama_base_url, request.model or settings.llm_model)
    fragments = search(request.question, settings.top_k)
    reply = llm.chat(SYSTEM, build_user_message(request.question, fragments))
    content = reply["message"]["content"]
    try:
        parsed = json.loads(content)
    except json.JSONDecodeError:
        parsed = {"answer": content, "source": None}
    number = parsed.get("source")
    cited = fragments[number - 1] if isinstance(number, int) and 1 <= number <= len(fragments) else None
    answer = parsed.get("answer", "")
    check = {"status": "skipped", "reason": "нет источника", "prompt_tokens": 0, "completion_tokens": 0}
    if settings.verify_enabled and cited and answer:
        check = verify.check(llm, request.question, answer, cited)
    tokens = {
        "prompt_tokens": reply.get("prompt_eval_count", 0),
        "completion_tokens": reply.get("eval_count", 0),
        "verify_prompt_tokens": check["prompt_tokens"],
        "verify_completion_tokens": check["completion_tokens"],
    }
    source = {"file": cited["file"], "heading": cited["heading"]} if cited else None
    result = {
        "answer": answer,
        "source": source,
        "verification": {"status": check["status"], "reason": check["reason"]},
        "model": llm.model,
        "fragments": [
            {"score": round(item["score"], 4), "file": item["file"], "heading": item["heading"]}
            for item in fragments
        ],
        **tokens,
        "latency_ms": round((time.perf_counter() - started) * 1000),
    }
    storage.log(request.question, answer, source, result["verification"], tokens, result["latency_ms"], llm.model)
    return result
