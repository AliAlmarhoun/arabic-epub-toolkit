"""A deliberately small, documented Markdown manuscript format."""

from dataclasses import asdict, dataclass, field
from hashlib import sha256
import json
import re


@dataclass
class BookMetadata:
    title: str = "كتاب بلا عنوان"
    author: str = "غير معروف"
    language: str = "ar"
    identifier: str = ""
    rights: str = "Rights not specified"
    source: str = ""


@dataclass
class Block:
    kind: str
    text: str
    level: int = 2


@dataclass
class Chapter:
    title: str
    blocks: list[Block] = field(default_factory=list)


def book_fingerprint(meta: BookMetadata, chapters: list[Chapter]) -> str:
    """Stable content identity shared by EPUB and JSONL exports."""
    data = {"metadata": asdict(meta), "chapters": [asdict(c) for c in chapters]}
    return sha256(json.dumps(data, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def parse_markdown_book(source: str) -> tuple[BookMetadata, list[Chapter]]:
    """Parse flat front matter, # chapters, headings, quotes, and || poetry.

    Inline Markdown and raw HTML are literal text. No code or HTML is executed.
    """
    lines = source.lstrip("\ufeff").splitlines()
    values = {}
    if lines and lines[0].strip() == "---":
        end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
        if end is None:
            raise ValueError("Front matter must end with ---")
        for line in lines[1:end]:
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            key, sep, value = line.partition(":")
            if not sep or key.strip() not in BookMetadata.__dataclass_fields__:
                raise ValueError("Unsupported metadata field: " + line)
            key, value = key.strip(), value.strip()
            if key in values:
                raise ValueError("Duplicate metadata field: " + key)
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            if not value:
                raise ValueError("Empty metadata field: " + key)
            values[key] = value
        lines = lines[end + 1:]
    meta = BookMetadata(**values)
    if not re.fullmatch(r"[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8})*", meta.language):
        raise ValueError("language must be a language tag, e.g. ar or ar-SA")
    chapters = []
    current = None
    pending = []

    def ensure_chapter():
        nonlocal current
        if current is None:
            current = Chapter(meta.title)
            chapters.append(current)

    def flush():
        if pending:
            ensure_chapter()
            current.blocks.append(Block("paragraph", " ".join(pending)))
            pending.clear()

    for line in lines:
        heading = re.match(r"^(#{1,6})\s+(.+?)\s*#*\s*$", line)
        if not line.strip():
            flush()
        elif heading:
            flush()
            level, text = len(heading[1]), heading[2]
            if level == 1:
                current = Chapter(text)
                chapters.append(current)
            else:
                ensure_chapter()
                current.blocks.append(Block("heading", text, level))
        elif line.lstrip().startswith(">"):
            flush()
            ensure_chapter()
            current.blocks.append(Block("quote", line.lstrip()[1:].strip()))
        elif "||" in line:
            flush()
            ensure_chapter()
            current.blocks.append(Block("verse", line.strip()))
        else:
            pending.append(line.strip())
    flush()
    if not chapters or not any(c.blocks for c in chapters):
        raise ValueError("Manuscript has no reading content")
    return meta, chapters
