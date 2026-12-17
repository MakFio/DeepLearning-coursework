import math
import sqlite3
from datetime import datetime, timezone

from .config import settings

SCHEMA = """CREATE TABLE IF NOT EXISTS requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    question TEXT NOT NULL,
    model TEXT,
    answer TEXT NOT NULL,
    source_file TEXT,
    source_heading TEXT,
    verification TEXT NOT NULL,
    prompt_tokens INTEGER NOT NULL,
    completion_tokens INTEGER NOT NULL,
    verify_prompt_tokens INTEGER NOT NULL,
    verify_completion_tokens INTEGER NOT NULL,
    latency_ms INTEGER NOT NULL
)"""


def _connect() -> sqlite3.Connection:
    """Открывает журнал запросов и создаёт таблицу при первом обращении."""
    connection = sqlite3.connect(settings.sqlite_path)
    connection.execute(SCHEMA)
    columns = [row[1] for row in connection.execute("PRAGMA table_info(requests)")]
    if "model" not in columns:  # журнал создан до появления колонки модели
        connection.execute("ALTER TABLE requests ADD COLUMN model TEXT")
        connection.commit()
    return connection


def _percentile(values: list[int], share: float) -> int:
    """Считает перцентиль по ряду значений методом ближайшего ранга."""
    ordered = sorted(values)
    index = math.ceil(share * len(ordered)) - 1
    return ordered[max(index, 0)]


def log(question: str, answer: str, source: dict | None, verification: dict, tokens: dict, latency_ms: int, model: str) -> None:
    """Записывает вопрос, ответ, источник, вердикт верификации и метрики в журнал."""
    connection = _connect()
    with connection:
        connection.execute(
            "INSERT INTO requests (created_at, question, model, answer, source_file, source_heading, verification,"
            " prompt_tokens, completion_tokens, verify_prompt_tokens, verify_completion_tokens, latency_ms)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                datetime.now(timezone.utc).isoformat(timespec="seconds"),
                question,
                model,
                answer,
                source["file"] if source else None,
                source["heading"] if source else None,
                verification["status"],
                tokens["prompt_tokens"],
                tokens["completion_tokens"],
                tokens["verify_prompt_tokens"],
                tokens["verify_completion_tokens"],
                latency_ms,
            ),
        )
    connection.close()


def stats() -> dict:
    """Считает сводные метрики по журналу запросов."""
    connection = _connect()
    with connection:
        rows = connection.execute(
            "SELECT latency_ms, source_file IS NULL, verification, prompt_tokens, completion_tokens,"
            " verify_prompt_tokens, verify_completion_tokens FROM requests"
        ).fetchall()
    connection.close()
    if not rows:
        return {
            "requests": 0,
            "latency_ms_mean": 0,
            "latency_ms_p95": 0,
            "refusal_share": 0.0,
            "confirmed": 0,
            "rejected": 0,
            "skipped": 0,
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "verify_prompt_tokens": 0,
            "verify_completion_tokens": 0,
        }
    latencies = [row[0] for row in rows]
    refusals = sum(1 for row in rows if row[1])
    return {
        "requests": len(rows),
        "latency_ms_mean": round(sum(latencies) / len(latencies)),
        "latency_ms_p95": _percentile(latencies, 0.95),
        "refusal_share": round(refusals / len(rows), 4),
        "confirmed": sum(1 for row in rows if row[2] == "confirmed"),
        "rejected": sum(1 for row in rows if row[2] == "rejected"),
        "skipped": sum(1 for row in rows if row[2] == "skipped"),
        "prompt_tokens": sum(row[3] for row in rows),
        "completion_tokens": sum(row[4] for row in rows),
        "verify_prompt_tokens": sum(row[5] for row in rows),
        "verify_completion_tokens": sum(row[6] for row in rows),
    }
