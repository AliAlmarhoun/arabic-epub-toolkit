"""Arabic publishing utilities. No network calls or runtime dependencies."""

from .compliance import check_public_domain_status
from .epub_builder import build_rtl_epub
from .exporter import export_jsonl_chunks, export_markdown
from .normalizer import normalize_arabic, isolate_ltr_runs
from .parser import BookMetadata, Block, Chapter, parse_markdown_book

__version__ = "0.1.0"
__all__ = [
    "BookMetadata", "Block", "Chapter", "parse_markdown_book", "build_rtl_epub",
    "export_jsonl_chunks", "export_markdown", "normalize_arabic", "isolate_ltr_runs",
    "check_public_domain_status",
]
