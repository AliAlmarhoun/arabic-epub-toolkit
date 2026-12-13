"""Run after `python -m pip install -e .` from the repository root."""

from pathlib import Path
from arabic_epub_toolkit import build_rtl_epub, export_jsonl_chunks, export_markdown, parse_markdown_book

root = Path(__file__).parent
meta, chapters = parse_markdown_book((root / "sample_turath.md").read_text(encoding="utf-8"))
output = root / "output"
build_rtl_epub(meta, chapters, output / "sample_turath.epub")
count = export_jsonl_chunks(meta, chapters, output / "sample_turath.jsonl", max_words_per_chunk=60)
export_markdown(meta, chapters, output / "sample_turath.md")
print(f"Created EPUB, Markdown, and {count} JSONL chunks in {output}")
