import argparse
import os
from pathlib import Path

import mlflow

from make_report import load, summarize

BASE = Path(__file__).resolve().parent
PARAMS = {
    "llm_model": os.environ.get("LLM_MODEL", "qwen3:1.7b"),
    "embedding_model": os.environ.get("EMBEDDING_MODEL", "intfloat/multilingual-e5-small"),
    "top_k": int(os.environ.get("TOP_K", 5)),
    "chunk_words": int(os.environ.get("CHUNK_WORDS", 120)),
    "verify_enabled": os.environ.get("VERIFY_ENABLED", "true").lower() == "true",
}


def main():
    parser = argparse.ArgumentParser(description="Логирует метрики прогона набора вопросов в MLflow.")
    parser.add_argument("--file", default="results.jsonl", help="файл результатов в каталоге eval")
    parser.add_argument("--run-name", required=True, help="имя запуска в MLflow")
    args = parser.parse_args()
    rows = load(BASE / args.file)
    report = summarize(rows)
    metrics = {
        "keywords_ok": report["keywords_ok"],
        "source_match": report["source_match"],
        "both": report["both"],
        "refusals": report["refusals"],
        "keywords_share": report["keywords_ok"] / report["answerable"],
        "source_share": report["source_match"] / report["answerable"],
        "both_share": report["both"] / report["answerable"],
        "refusal_share": report["refusals"] / report["unanswerable"],
        "latency_mean_ms": report["lat_mean"],
        "latency_p50_ms": report["lat_p50"],
        "latency_p95_ms": report["lat_p95"],
        "latency_max_ms": report["lat_max"],
    }
    params = {**PARAMS, "questions": len(rows)}
    mlflow.set_tracking_uri(os.environ.get("MLFLOW_TRACKING_URI", "http://mlflow:5000"))
    mlflow.set_experiment(os.environ.get("MLFLOW_EXPERIMENT", "coursework-rag"))
    with mlflow.start_run(run_name=args.run_name):
        mlflow.log_params(params)
        mlflow.log_metrics(metrics)
        mlflow.set_tag("results_file", args.file)
    print(f"готово: запуск {args.run_name}, строк {len(rows)}")


if __name__ == "__main__":
    main()
