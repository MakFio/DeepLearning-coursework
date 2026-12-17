import re
from dataclasses import dataclass
from pathlib import Path

BREADCRUMB = re.compile(r"^\[Документация Yandex Cloud\]")
HEADING = re.compile(r"^(#{1,6})\s+(.*)$")
YFM_TAG = re.compile(r"\{%.*?%\}")
ANCHOR = re.compile(r"\s*\{#[^}]*\}")
MIN_WORDS = 4


@dataclass
class Chunk:
    """Фрагмент корпуса с привязкой к файлу и разделу."""

    source: str
    heading: str
    text: str


def _flush(buf: list[str], trail: list[str], blocks: list[tuple[list[str], str]]) -> None:
    if buf:
        blocks.append((list(trail), "\n".join(buf)))
        buf.clear()


def parse_markdown(text: str) -> list[tuple[list[str], str]]:
    """Делит документ на блоки по заголовкам и пустым строкам."""
    blocks: list[tuple[list[str], str]] = []
    trail: list[str] = []
    buf: list[str] = []
    for raw in text.splitlines():
        line = YFM_TAG.sub("", raw).rstrip()
        if BREADCRUMB.match(line):
            continue
        match = HEADING.match(line)
        if match:
            _flush(buf, trail, blocks)
            level = len(match.group(1))
            title = ANCHOR.sub("", match.group(2)).strip()
            trail = trail[: level - 1] + [title]
        elif not line.strip():
            _flush(buf, trail, blocks)
        else:
            buf.append(line)
    _flush(buf, trail, blocks)
    return blocks


def split_oversize(text: str, chunk_words: int) -> list[str]:
    """Режет слишком крупный блок по строкам на части до chunk_words слов."""
    if len(text.split()) <= chunk_words:
        return [text]
    parts: list[str] = []
    buf: list[str] = []
    size = 0
    for line in text.splitlines():
        words = len(line.split())
        if buf and size + words > chunk_words:
            parts.append("\n".join(buf))
            buf, size = [], 0
        buf.append(line)
        size += words
    if buf:
        parts.append("\n".join(buf))
    return parts


def merge_blocks(blocks: list[tuple[list[str], str]], chunk_words: int) -> list[dict]:
    """Склеивает соседние блоки одного раздела до chunk_words слов."""
    merged: list[dict] = []
    for trail, text in blocks:
        words = len(text.split())
        if merged and merged[-1]["trail"] == trail and merged[-1]["words"] + words <= chunk_words:
            merged[-1]["text"] += "\n" + text
            merged[-1]["words"] += words
        else:
            merged.append({"trail": trail, "text": text, "words": words})
    return merged


def load_corpus(root: Path, chunk_words: int) -> list[Chunk]:
    """Читает Markdown-файлы корпуса и возвращает готовые фрагменты."""
    chunks: list[Chunk] = []
    for path in sorted(root.rglob("*.md")):
        source = path.relative_to(root).as_posix()
        blocks = parse_markdown(path.read_text(encoding="utf-8"))
        for item in merge_blocks(blocks, chunk_words):
            for piece in split_oversize(item["text"], chunk_words):
                if len(piece.split()) < MIN_WORDS:
                    continue
                chunks.append(Chunk(source=source, heading=" > ".join(item["trail"]), text=piece))
    return chunks
