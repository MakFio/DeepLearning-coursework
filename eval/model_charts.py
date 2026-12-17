import math

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from make_report import BASE, OUT, load, summarize

RUNS = [
    ("qwen3:0.6b", "results_prompt_full_0_6b.jsonl"),
    ("qwen3:1.7b", "results_prompt_full_1_7b.jsonl"),
    ("qwen3:4b", "results_prompt_full_4b.jsonl"),
]
COLORS = ["#8c8c8c", "#2f6fdd", "#2e9e5b"]
QUALITY = [
    ("keywords_ok", "Ключевые слова"),
    ("source_match", "Источник"),
    ("both", "Источник и слова"),
]
LATENCY = [
    ("lat_mean", "Среднее"),
    ("lat_p50", "p50"),
    ("lat_p95", "p95"),
    ("lat_max", "Максимум"),
]


def grouped_bars(name, title, groups, values, labels, top, suffix):
    """Рисует сгруппированные столбцы по метрикам и моделям."""
    figure, axes = plt.subplots(figsize=(8, 4.5))
    width = 0.8 / len(labels)
    for index, label in enumerate(labels):
        offsets = [position + (index - (len(labels) - 1) / 2) * width for position in range(len(groups))]
        series = [row[index] for row in values]
        bars = axes.bar(offsets, series, width, label=label, color=COLORS[index])
        for bar, value in zip(bars, series):
            axes.annotate(
                f"{round(value)}{suffix}",
                (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                ha="center",
                va="bottom",
                fontsize=8,
            )
    axes.set_xticks(range(len(groups)))
    axes.set_xticklabels(groups)
    axes.set_ylim(0, top)
    axes.set_title(title)
    axes.set_ylabel(suffix.strip())
    axes.grid(axis="y", alpha=0.3)
    axes.legend()
    figure.tight_layout()
    figure.savefig(OUT / name)
    plt.close(figure)
    print(f"готово: {OUT / name}")


def main():
    """Строит графики сравнения моделей на общем промпте."""
    OUT.mkdir(parents=True, exist_ok=True)
    runs = []
    for label, name in RUNS:
        path = BASE / name
        if path.exists():
            runs.append((label, summarize(load(path))))
            print(f"{name}: загружен")
    labels = [label for label, _ in runs]
    quality = [[round(100 * report[key] / report["answerable"]) for _, report in runs] for key, _ in QUALITY]
    quality.append([round(100 * report["refusals"] / report["unanswerable"]) for _, report in runs])
    grouped_bars(
        "quality_models.svg",
        "Качество ответов по моделям",
        [caption for _, caption in QUALITY] + ["Корректные отказы"],
        quality,
        labels,
        100,
        "%",
    )
    latency = [[report[key] for _, report in runs] for key, _ in LATENCY]
    top = max(5000, math.ceil(max(max(row) for row in latency) / 5000) * 5000)
    grouped_bars(
        "latency_models.svg",
        "Латентность ответов по моделям",
        [caption for _, caption in LATENCY],
        latency,
        labels,
        top,
        " мс",
    )


if __name__ == "__main__":
    main()
