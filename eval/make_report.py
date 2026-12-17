import json
import math
from pathlib import Path

BASE = Path(__file__).resolve().parent
OUT = BASE.parent / "screenshots"
RUNS = [
    ("base", "До правки промпта", "results_baseline.jsonl"),
    ("new", "После правки", "results.jsonl"),
]
COLORS = {"base": "#9aa0a6", "new": "#2f6fdd"}
STATUS_COLORS = {
    "pass": "#2e9e5b",
    "partial": "#e0b02e",
    "fail": "#d24b4b",
    "refusal_ok": "#3f7fbf",
    "refusal_bad": "#e07b39",
}
STATUS_TEXT = {
    "pass": "#ffffff",
    "partial": "#1f2328",
    "fail": "#ffffff",
    "refusal_ok": "#ffffff",
    "refusal_bad": "#1f2328",
}
STATUS_LABELS = [
    ("pass", "источник и слова"),
    ("partial", "частично"),
    ("fail", "не пройден"),
    ("refusal_ok", "корректный отказ"),
    ("refusal_bad", "лишний ответ"),
]


def escape(value: str) -> str:
    """Экранирует спецсимволы для вставки в SVG."""
    return str(value).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def text(x: float, y: float, value: str, size: int = 12, anchor: str = "start", color: str = "#1f2328", weight: str = "normal") -> str:
    """Собирает элемент text для SVG-документа."""
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" '
        f'fill="{color}" font-weight="{weight}">{escape(value)}</text>'
    )


def header(width: int, height: int, title: str) -> list[str]:
    """Начинает SVG-документ и добавляет заголовок графика."""
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" font-family="Segoe UI, Arial, sans-serif">',
        f'<rect width="{width}" height="{height}" fill="#ffffff"/>',
        text(24, 32, title, 15, "start", "#1f2328", "bold"),
    ]
    return parts


def save(path: Path, parts: list[str]) -> None:
    """Закрывает SVG-документ и сохраняет его в файл."""
    parts.append("</svg>")
    path.write_text("\n".join(parts), encoding="utf-8")
    print(f"готово: {path}")


def load(path: Path) -> list[dict]:
    """Читает файл результатов и сортирует строки по идентификатору вопроса."""
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    rows.sort(key=lambda row: row["id"])
    return rows


def status_of(row: dict) -> str:
    """Определяет статус вопроса: пройден, частично, не пройден или отказ."""
    if not row["answerable"]:
        return "refusal_ok" if row.get("verification") == "skipped" else "refusal_bad"
    keywords = row.get("keywords_ok") is True
    source = row.get("source_match") is True
    if keywords and source:
        return "pass"
    if keywords or source:
        return "partial"
    return "fail"


def share(part: int, whole: int) -> int:
    """Считает долю в процентах, при пустом знаменателе возвращает ноль."""
    return round(100 * part / whole) if whole else 0


def summarize(rows: list[dict]) -> dict:
    """Считает метрики прогона: пройденные вопросы, отказы, латентность и статусы."""
    answerable = [row for row in rows if row["answerable"]]
    unanswerable = [row for row in rows if not row["answerable"]]
    latency = sorted(row["latency_ms"] for row in rows if "latency_ms" in row)

    def percentile(share_value: float) -> int:
        index = max(0, math.ceil(share_value * len(latency)) - 1)
        return latency[index]

    return {
        "answerable": len(answerable),
        "unanswerable": len(unanswerable),
        "keywords_ok": sum(1 for row in answerable if row.get("keywords_ok") is True),
        "source_match": sum(1 for row in answerable if row.get("source_match") is True),
        "both": sum(
            1
            for row in answerable
            if row.get("keywords_ok") is True and row.get("source_match") is True
        ),
        "refusals": sum(1 for row in unanswerable if row.get("verification") == "skipped"),
        "lat_mean": round(sum(latency) / len(latency)),
        "lat_p50": percentile(0.5),
        "lat_p95": percentile(0.95),
        "lat_max": latency[-1],
        "ids": [row["id"] for row in rows],
        "status": [status_of(row) for row in rows],
    }


def bar_chart(path: Path, title: str, groups: list[tuple[str, list[float]]], series: list[tuple[str, str]], top_value: float, suffix: str) -> None:
    """Рисует столбцы по группам метрик и сохраняет график в SVG."""
    width, height = 720, 380
    left, top, bottom = 80, 70, 60
    plot_w = width - left - 30
    plot_h = height - top - bottom
    parts = header(width, height, title)
    for step in range(0, 101, 25):
        value = top_value * step / 100
        y = top + plot_h - plot_h * step / 100
        parts.append(f'<line x1="{left}" y1="{y:.1f}" x2="{left + plot_w}" y2="{y:.1f}" stroke="#e3e6ea"/>')
        parts.append(text(left - 10, y + 4, f"{round(value)}{suffix}", 11, "end", "#6b7280"))
    group_w = plot_w / len(groups)
    bar_w = group_w / (len(series) + 1)
    for index, (label, values) in enumerate(groups):
        gx = left + index * group_w
        for line, value in enumerate(values):
            bar_h = plot_h * value / top_value
            x = gx + bar_w * (line + 0.5)
            y = top + plot_h - bar_h
            parts.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w * 0.8:.1f}" height="{bar_h:.1f}" '
                f'fill="{series[line][1]}"/>'
            )
            parts.append(text(x + bar_w * 0.4, y - 6, f"{round(value)}{suffix}", 11, "middle"))
        parts.append(text(gx + group_w / 2, top + plot_h + 24, label, 12, "middle"))
    legend_x = width - 210
    for line, (label, color) in enumerate(series):
        y = 24 + line * 20
        parts.append(f'<rect x="{legend_x}" y="{y - 10}" width="12" height="12" fill="{color}"/>')
        parts.append(text(legend_x + 18, y, label, 12))
    save(path, parts)


def matrix(path: Path, title: str, runs: list[tuple[str, dict]]) -> None:
    """Рисует матрицу прохождения вопросов по прогонам."""
    columns, cell_w, cell_h = 11, 56, 28
    left, top = 80, 70
    block = 20 + 5 * cell_h + 30
    width = left + columns * cell_w + 30
    height = top + len(runs) * block + 60
    parts = header(width, height, title)
    for index, (label, data) in enumerate(runs):
        y0 = top + index * block
        parts.append(text(left, y0, label, 13, "start", "#1f2328", "bold"))
        for order, (qid, state) in enumerate(zip(data["ids"], data["status"])):
            row, column = divmod(order, columns)
            x = left + column * cell_w
            y = y0 + 10 + row * cell_h
            parts.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell_w - 4}" height="{cell_h - 4}" rx="4" '
                f'fill="{STATUS_COLORS[state]}"/>'
            )
            parts.append(text(x + (cell_w - 4) / 2, y + 17, qid, 10, "middle", STATUS_TEXT[state]))
    legend_y = height - 26
    for order, (state, label) in enumerate(STATUS_LABELS):
        x = left + order * 130
        parts.append(f'<rect x="{x}" y="{legend_y - 11}" width="12" height="12" fill="{STATUS_COLORS[state]}"/>')
        parts.append(text(x + 18, legend_y, label, 11))
    save(path, parts)


def main() -> None:
    """Собирает графики сравнения промптов по файлам результатов."""
    OUT.mkdir(parents=True, exist_ok=True)
    data = []
    for key, label, name in RUNS:
        rows = load(BASE / name)
        data.append((key, label, summarize(rows)))
        print(f"{name}: строк {len(rows)}")
    series = [(label, COLORS[key]) for key, label, _ in data]
    groups = [
        (label, [share(item[2][metric], item[2]["answerable"]) for item in data])
        for metric, label in [
            ("keywords_ok", "Ключевые слова"),
            ("source_match", "Источник"),
            ("both", "Источник и слова"),
        ]
    ]
    groups.append(("Отказы без ответа", [share(item[2]["refusals"], item[2]["unanswerable"]) for item in data]))
    bar_chart(OUT / "quality_compare.svg", "Качество ответов: доля пройденных вопросов", groups, series, 100, "%")
    latency_groups = [
        (label, [item[2][metric] for item in data])
        for metric, label in [
            ("lat_mean", "Среднее"),
            ("lat_p50", "p50"),
            ("lat_p95", "p95"),
            ("lat_max", "Максимум"),
        ]
    ]
    top_value = max(5000, math.ceil(max(value for _, values in latency_groups for value in values) / 5000) * 5000)
    bar_chart(OUT / "latency_compare.svg", "Латентность ответов", latency_groups, series, top_value, " мс")
    matrix(OUT / "questions_matrix.svg", "Прохождение вопросов", [(label, item) for _, label, item in data])


if __name__ == "__main__":
    main()
