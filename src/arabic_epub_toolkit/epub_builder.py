"""Generate self-contained, reflowable EPUB 3 packages with RTL reading order."""

from datetime import datetime, timezone
from html import escape
from pathlib import Path
import re
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED

from .normalizer import isolate_ltr_runs
from .parser import BookMetadata, Chapter, book_fingerprint

CSS = """body { text-align: start; font-family: serif;
line-height: 1.9; margin: 5%; } h1, h2, h3 { line-height: 1.5; }
p { orphans: 2; widows: 2; }
blockquote { margin-inline: 1.5em; border-inline-start: .15em solid #888;
padding-inline-start: 1em; } .verse { text-align: center; break-inside: avoid; }
.hemistich { display: inline-block; padding-inline: .5em; }
"""


def _document(title: str, language: str, body: str) -> str:
    return ('<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE html>\n'
            '<html xmlns="http://www.w3.org/1999/xhtml" '
            'xmlns:epub="http://www.idpf.org/2007/ops" '
            f'xml:lang="{escape(language)}" lang="{escape(language)}" dir="rtl">'
            f'<head><title>{escape(title)}</title>'
            '<link rel="stylesheet" type="text/css" href="style.css"/>'
            f'</head><body>{body}</body></html>')


def build_rtl_epub(meta: BookMetadata, chapters: list[Chapter], output_path) -> Path:
    """Write an EPUB from parsed chapters, preserving diacritics and source text."""
    if not chapters or not any(c.blocks for c in chapters):
        raise ValueError("At least one nonempty chapter is required")
    if not meta.title.strip() or not meta.author.strip():
        raise ValueError("title and author must not be empty")
    if not re.fullmatch(r"[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8})*", meta.language):
        raise ValueError("Invalid language tag")
    modified = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    identifier = meta.identifier or "urn:sha256:" + book_fingerprint(meta, chapters)
    manifest = ['<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
                '<item id="css" href="style.css" media-type="text/css"/>']
    spine, links, documents = [], [], {}
    for number, chapter in enumerate(chapters, 1):
        name = f"chapter-{number:04d}"
        manifest.append(f'<item id="{name}" href="{name}.xhtml" media-type="application/xhtml+xml"/>')
        spine.append(f'<itemref idref="{name}"/>')
        links.append(f'<li><a href="{name}.xhtml">{isolate_ltr_runs(chapter.title)}</a></li>')
        body = [f'<h1>{isolate_ltr_runs(chapter.title)}</h1>']
        for block in chapter.blocks:
            if block.kind == "verse":
                halves = block.text.split("||")
                body.append('<p class="verse">' + ' '.join(
                    '<span class="hemistich">' + isolate_ltr_runs(s.strip()) + '</span>' for s in halves) + '</p>')
            elif block.kind == "heading":
                level = max(2, min(block.level, 6))
                body.append(f'<h{level}>{isolate_ltr_runs(block.text)}</h{level}>')
            elif block.kind == "quote":
                body.append('<blockquote><p>' + isolate_ltr_runs(block.text) + '</p></blockquote>')
            elif block.kind == "paragraph":
                body.append('<p>' + isolate_ltr_runs(block.text) + '</p>')
            else:
                raise ValueError("Unsupported block kind: " + block.kind)
        documents[f"EPUB/{name}.xhtml"] = _document(chapter.title, meta.language, "\n".join(body))
    nav = '<nav epub:type="toc" id="toc"><h1>المحتويات</h1><ol>' + ''.join(links) + '</ol></nav>'
    package = ('<?xml version="1.0" encoding="utf-8"?>'
        '<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="book-id" dir="rtl">'
        '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">'
        f'<dc:identifier id="book-id">{escape(identifier)}</dc:identifier>'
        f'<dc:title>{escape(meta.title)}</dc:title><dc:creator>{escape(meta.author)}</dc:creator>'
        f'<dc:language>{escape(meta.language)}</dc:language><dc:rights>{escape(meta.rights)}</dc:rights>'
        + (f'<dc:source>{escape(meta.source)}</dc:source>' if meta.source else '')
        + f'<meta property="dcterms:modified">{modified}</meta></metadata>'
        + '<manifest>' + ''.join(manifest) + '</manifest>'
        + '<spine page-progression-direction="rtl">' + ''.join(spine) + '</spine></package>')
    container = ('<?xml version="1.0" encoding="utf-8"?>'
        '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
        '<rootfiles><rootfile full-path="EPUB/package.opf" media-type="application/oebps-package+xml"/>'
        '</rootfiles></container>')
    documents.update({"EPUB/package.opf": package, "EPUB/nav.xhtml": _document("المحتويات", meta.language, nav),
                      "META-INF/container.xml": container, "EPUB/style.css": CSS})
    # Validate all generated XML before touching the destination.
    for name, content in documents.items():
        if not name.endswith(".css"):
            ET.fromstring(content)
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(path, "w", compression=ZIP_DEFLATED) as archive:
        archive.writestr("mimetype", b"application/epub+zip", compress_type=ZIP_STORED)
        for name, content in documents.items():
            archive.writestr(name, content.encode("utf-8"))
    return path
