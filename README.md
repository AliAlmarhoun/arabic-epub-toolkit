# Arabic EPUB Toolkit · أدوات الكتب العربية

Turn a small Arabic Markdown manuscript into a reflowable RTL EPUB, or export
paragraph-preserving JSONL for search and retrieval. Everything runs locally,
with **zero Python runtime dependencies**. Python 3.10 or newer is required.

This is an initial, usable text-processing toolkit, not a complete library platform.
It does not extract PDFs, perform OCR, correct Arabic grammar, derive roots,
generate embeddings, or train models. Those integrations remain future work.

## Quick start

```sh
git clone https://github.com/AliAlmarhoun/arabic-epub-toolkit.git
cd arabic-epub-toolkit
python -m pip install -e .
python -m arabic_epub_toolkit build-epub examples/sample_turath.md -o book.epub
python -m arabic_epub_toolkit export-jsonl examples/sample_turath.md -o book.jsonl
python examples/run_demo.py
```

Installing also provides the shorter `aet` command. If your Python Scripts directory
is not on PATH, use `python -m arabic_epub_toolkit` as shown above.

## Commands

```sh
# Preserve the reading text, Arabic diacritics, quotes, and poetic hemistichs.
aet build-epub manuscript.md -o book.epub

# Original text plus a separate normalized search_text field and source metadata.
aet export-jsonl manuscript.md -o book.jsonl --max-words 200
aet export-markdown manuscript.md -o clean.md

# Lossy normalization is opt-in for a separate plain-text file.
aet normalize raw.txt -o search.txt
aet normalize raw.txt -o search.txt --keep-tashkeel --normalize-ta-marbuta

# Only a configurable death-year metadata screen; not rights clearance.
aet check-pd --death-year 965 --current-year 2026 --term-years 70
```

Commands refuse to overwrite existing outputs unless `--force` is supplied, and
always refuse to overwrite the input file. No files are uploaded or downloaded.
The normalizer removes common Arabic diacritics and tatweel, expands presentation
forms, folds Alef variants, and folds Alef Maqsura to Yaa. Ta Marbuta folding is
disabled by default because it loses useful information.

## Manuscript format

The parser accepts a **small Markdown subset**, not full CommonMark or YAML:

```markdown
---
title: رحلة الحروف
author: اسم المؤلف
language: ar
rights: Permission or license for this particular source edition
source: Source URL or catalog reference
---

# الفصل الأول

هَذَا نَصٌّ عَرَبِيٌّ فيه Python 3.10 وEPUB 3.

## عنوان فرعي

> نص مقتبس.

صدر البيت || عجز البيت
```

- Flat, single-line front matter: `title`, `author`, `language`, `identifier`,
  `rights`, and `source`. Outer single/double quotes are optional. Nested YAML,
  escapes, lists, and multiline values are unsupported. Unknown/duplicate keys fail.
- `#` starts a chapter; `##` through `######` become subheadings.
- Blank lines separate paragraphs. Wrapped lines in a paragraph are joined.
- Each `>` line is a quote block; each line containing `||` is a poetic verse.
- Raw HTML, links, emphasis, tables, lists, code fences, images, and footnotes
  are not interpreted. Markup is displayed literally and escaped safely in EPUB.
- Text before the first chapter is retained in a separate opening chapter.

The included `sample_turath.md` is **original demonstration text**, not a historical
edition. Its text is dedicated under CC0-1.0; the software is MIT licensed.

## Python API

```python
from pathlib import Path
from arabic_epub_toolkit import (
    parse_markdown_book, build_rtl_epub, export_jsonl_chunks, normalize_arabic,
)

meta, chapters = parse_markdown_book(Path("manuscript.md").read_text(encoding="utf-8"))
build_rtl_epub(meta, chapters, "book.epub")
export_jsonl_chunks(meta, chapters, "book.jsonl", max_words_per_chunk=200)
assert normalize_arabic("إِلَـى مَدْرَسَةٍ") == "الي مدرسة"
```

## EPUB and retrieval details

The EPUB writer targets the [EPUB 3.3 specification](https://www.w3.org/TR/epub-33/).
The OPF version remains `3.0`, as specified for EPUB 3 publications. It creates an
uncompressed first `mimetype` entry, an OCF container, an OPF manifest and RTL
spine, a linked navigation document, and UTF-8 XHTML chapters with `dir="rtl"`
and language tags. Latin runs are escaped and isolated with `<bdi dir="ltr">`.
No font is bundled; Arabic shaping and typography depend on the reading system.

JSONL records include `id`, `book_id`, `metadata`, `chapter`, `chapter_index`,
zero-based `block_start` (inclusive) / `block_end` (exclusive), `text`,
`search_text`, `word_count`, and `over_limit`. Chapter numbering starts at one.
Paragraphs and verses remain whole: `--max-words` is a **soft limit**, with large
blocks marked `over_limit: true`. Chunks never cross chapters. Content hashes make
IDs stable for identical inputs and different when the source changes. An explicit
metadata `identifier` is shared by EPUB and JSONL; otherwise a content hash is used.
These are retrieval documents, not supervised fine-tuning question/answer pairs.

## Rights metadata

Software licensing does not license books processed with it. Keep source and rights
information for every edition. The optional `check-pd` utility merely evaluates a
configurable whole-calendar-year threshold on one author's death-year metadata.
It returns `unknown`, `within_configured_term`, or `candidate_for_review`.
It does not determine legal status, account for jurisdiction-specific rules,
clear translations or editions, or grant permission to distribute anything.

## Development and validation

```sh
python -m pip install -e .
python -m unittest discover -s tests -v
python examples/run_demo.py
python -m pip install build twine
python -m build
python -m twine check dist/*
# Requires Java; downloads a checksum-verified EPUBCheck release.
python tools/check_epub.py examples/output/sample_turath.epub
```

Tests cover normalization, XML escaping, EPUB packaging/navigation, retained Arabic
text, paragraph and verse boundaries, stable IDs, metadata, and CLI failure paths.
CI tests Python 3.10-3.14 on Linux and Windows and validates the demo with EPUBCheck.
Before shipping a real book, also inspect it in your target EPUB reading system.

See [CONTRIBUTING.md](CONTRIBUTING.md) to contribute and
[PUBLISHING.md](PUBLISHING.md) for the optional PyPI release process.

The toolkit is maintained in this dedicated repository on the `main` branch.
GitHub Actions runs CI from `.github/workflows/ci.yml`; optional PyPI publishing
uses `.github/workflows/publish.yml`.

## بالعربية

حزمة بايثون محلية لإنشاء كتب EPUB باتجاه قراءة من اليمين إلى اليسار، وتنظيف
نسخة مستقلة للبحث، وتصدير نصوص JSONL مع بيانات المصدر. تبقى الحركات في نص
الكتاب الأصلي. لا تتضمن هذه النسخة تحويل PDF أو التعرف الضوئي على الحروف.
ابدأ بالمثال والأوامر أعلاه، واستخدم ملفات تملك حق معالجتها وتوزيعها.

## Next steps

- PDF text extraction and pluggable Arabic OCR with page provenance.
- Footnotes and richer Markdown support.
- Optional morphology adapters with explicit evaluation datasets.
- Reader compatibility testing and accessible typography options.

Contributions and reproducible Arabic layout examples are welcome. No adoption,
download, conversion-quality, or benchmark claims are made for this initial release.
