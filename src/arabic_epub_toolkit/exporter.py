"""Export original text alongside a normalized search field and source metadata."""

from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path

from .normalizer import normalize_arabic
from .parser import BookMetadata, Chapter, book_fingerprint


def export_jsonl_chunks(meta: BookMetadata, chapters: list[Chapter], output_path,
                       *, max_words_per_chunk: int = 200) -> int:
    """Keep paragraphs/verses whole. The limit is soft for an oversized block.

    Each row carries chapter and block offsets, original text, normalized text,
    and rights/source metadata. No synthetic training answers are invented.
    """
    if max_words_per_chunk < 1:
        raise ValueError("max_words_per_chunk must be positive")
    rows = []
    # Identity includes all content: revisions cannot silently reuse old chunk IDs.
    fingerprint = book_fingerprint(meta, chapters)
    for chapter_number, chapter in enumerate(chapters, 1):
        pending, start, word_count = [], 0, 0

        def emit(end):
            if not pending:
                return
            text = "\n\n".join(pending)
            chunk_id = sha256(f"{fingerprint}:{chapter_number}:{start}:{end}".encode()).hexdigest()
            rows.append({"id": chunk_id, "book_id": meta.identifier or "urn:sha256:" + fingerprint,
                         "metadata": asdict(meta), "chapter": chapter.title,
                         "chapter_index": chapter_number, "block_start": start, "block_end": end,
                         "text": text, "search_text": normalize_arabic(text),
                         "word_count": word_count, "over_limit": word_count > max_words_per_chunk})

        for index, block in enumerate(chapter.blocks):
            count = len(block.text.split())
            if pending and word_count + count > max_words_per_chunk:
                emit(index)
                pending, word_count = [], 0
            if not pending:
                start = index
            pending.append(block.text)
            word_count += count
        emit(len(chapter.blocks))
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    return len(rows)


def export_markdown(meta: BookMetadata, chapters: list[Chapter], output_path) -> Path:
    """Write canonical manuscript Markdown, preserving original Arabic text."""
    lines = ["---"]
    for key, value in asdict(meta).items():
        if value:
            # Parser treats the outer quotes literally; this is not general YAML.
            if "\n" in value or "\r" in value:
                raise ValueError("Metadata values must fit on one line")
            lines.append(f'{key}: "{value}"')
    lines += ["---", ""]
    for chapter in chapters:
        lines += ["# " + chapter.title, ""]
        for block in chapter.blocks:
            prefix = "#" * block.level + " " if block.kind == "heading" else "> " if block.kind == "quote" else ""
            lines += [prefix + block.text, ""]
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
    return path
