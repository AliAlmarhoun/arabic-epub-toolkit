import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZIP_STORED

from arabic_epub_toolkit import (
    BookMetadata, Block, Chapter, build_rtl_epub, check_public_domain_status,
    export_jsonl_chunks, export_markdown, isolate_ltr_runs, normalize_arabic, parse_markdown_book,
)
from arabic_epub_toolkit.cli import main
from arabic_epub_toolkit.epub_builder import CSS

SAMPLE = '''---
title: "كتاب & اختبار"
author: مؤلف تجريبي
language: ar-SA
source: https://example.org/book
rights: Original test fixture
---
# البداية
هَذَا كِتَابٌ، وفيه Python 3.10 و<a> & كلمات.

## فصل فرعي
> حكمة قصيرة.

صدر البيت || عجز البيت

# النهاية
النهاية.
'''
OPF = {"o": "http://www.idpf.org/2007/opf", "dc": "http://purl.org/dc/elements/1.1/"}
HTML = {"h": "http://www.w3.org/1999/xhtml"}


class ToolkitTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.meta, self.chapters = parse_markdown_book(SAMPLE)

    def test_normalization_preserves_original(self):
        original = "إِلَـى مَدْرَسَةٍ"
        self.assertEqual(normalize_arabic(original), "الي مدرسة")
        self.assertEqual(original, "إِلَـى مَدْرَسَةٍ")
        self.assertEqual(normalize_arabic("مدرسة", normalize_ta_marbuta=True), "مدرسه")

    def test_presentation_forms_and_latin(self):
        self.assertEqual(normalize_arabic("ﻻ ﷲ Python Ⅳ"), "لا الله Python Ⅳ")

    def test_keep_tashkeel(self):
        self.assertEqual(normalize_arabic("نَصٌّ", strip_tashkeel=False), "نَصٌّ")

    def test_isolate_latin_and_escape(self):
        fragment = isolate_ltr_runs('قال Python 3.10 <script> & https://example.org/a?b=1&c=2')
        tree = ET.fromstring("<p>" + fragment + "</p>")
        self.assertIn('dir="ltr"', fragment)
        self.assertIsNone(tree.find("script"))
        self.assertEqual("".join(tree.itertext()), 'قال Python 3.10 <script> & https://example.org/a?b=1&c=2')

    def test_bidi_is_markup_not_forbidden_epub_css(self):
        self.assertNotIn("direction:", CSS)
        self.assertNotIn("unicode-bidi:", CSS)
        tree = ET.fromstring("<p>" + isolate_ltr_runs("نص English 2026") + "</p>")
        self.assertEqual(tree.find("bdi").get("dir"), "ltr")

    def test_parser_structure(self):
        self.assertEqual(self.meta.title, "كتاب & اختبار")
        self.assertEqual(len(self.chapters), 2)
        self.assertEqual([b.kind for b in self.chapters[0].blocks], ["paragraph", "heading", "quote", "verse"])
        self.assertEqual(self.chapters[0].blocks[-1].text, "صدر البيت || عجز البيت")

    def test_parser_rejects_broken_front_matter(self):
        for value in ("---\ntitle: x", "---\nbogus: x\n---\ntext", "---\ntitle: a\ntitle: b\n---\ntext"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_markdown_book(value)

    def test_parser_rejects_empty_content(self):
        for value in ("", "# Title\n", "---\ntitle: x\n---"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_markdown_book(value)

    def test_parser_rejects_invalid_language(self):
        with self.assertRaises(ValueError):
            parse_markdown_book('---\nlanguage: ar\" evil=\"x\n---\ntext')

    def test_preamble_is_not_lost(self):
        _, chapters = parse_markdown_book("تمهيد\n\n# فصل\nنص")
        self.assertEqual(chapters[0].blocks[0].text, "تمهيد")
        self.assertEqual(len(chapters), 2)

    def test_epub_archive_and_xml(self):
        path = build_rtl_epub(self.meta, self.chapters, self.root / "book.epub")
        with ZipFile(path) as archive:
            self.assertEqual(archive.infolist()[0].filename, "mimetype")
            self.assertEqual(archive.infolist()[0].compress_type, ZIP_STORED)
            self.assertEqual(archive.read("mimetype"), b"application/epub+zip")
            for name in archive.namelist():
                if name.endswith((".xml", ".opf", ".xhtml")):
                    ET.fromstring(archive.read(name))
            package = ET.fromstring(archive.read("EPUB/package.opf"))
            self.assertEqual(package.find("o:spine", OPF).get("page-progression-direction"), "rtl")
            self.assertEqual(package.find("o:metadata/dc:title", OPF).text, self.meta.title)
            for item in package.findall("o:manifest/o:item", OPF):
                self.assertIn("EPUB/" + item.get("href"), archive.namelist())
            document = ET.fromstring(archive.read("EPUB/chapter-0001.xhtml"))
            self.assertEqual(document.get("dir"), "rtl")
            self.assertEqual(document.get("{http://www.w3.org/XML/1998/namespace}lang"), "ar-SA")
            text = "".join(document.itertext())
            self.assertIn("هَذَا كِتَابٌ", text)
            self.assertIn("<a> &", text)
            self.assertEqual(len(document.findall(".//h:span[@class='hemistich']", HTML)), 2)

    def test_epub_navigation_matches_spine(self):
        path = build_rtl_epub(self.meta, self.chapters, self.root / "book.epub")
        with ZipFile(path) as archive:
            nav = ET.fromstring(archive.read("EPUB/nav.xhtml"))
            links = nav.findall(".//h:a", HTML)
            self.assertEqual(len(links), len(self.chapters))
            for link in links:
                self.assertIn("EPUB/" + link.get("href"), archive.namelist())

    def test_invalid_xml_does_not_touch_destination(self):
        path = self.root / "book.epub"
        path.write_bytes(b"keep me")
        with self.assertRaises(ET.ParseError):
            build_rtl_epub(BookMetadata(title="bad\x00"), self.chapters, path)
        self.assertEqual(path.read_bytes(), b"keep me")

    def test_jsonl_has_provenance_and_original(self):
        path = self.root / "book.jsonl"
        count = export_jsonl_chunks(self.meta, self.chapters, path, max_words_per_chunk=8)
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(count, len(rows))
        self.assertEqual(len({r["id"] for r in rows}), count)
        self.assertIn("هَذَا", rows[0]["text"])
        self.assertIn("هذا", rows[0]["search_text"])
        self.assertEqual(rows[0]["metadata"]["source"], self.meta.source)
        for row in rows:
            blocks = self.chapters[row["chapter_index"] - 1].blocks[row["block_start"]:row["block_end"]]
            self.assertEqual(row["text"], "\n\n".join(b.text for b in blocks))

    def test_poetry_chunk_not_split(self):
        path = self.root / "verse.jsonl"
        export_jsonl_chunks(self.meta, [Chapter("x", [Block("verse", "أ ب ج || د ه و")])], path, max_words_per_chunk=2)
        row = json.loads(path.read_text(encoding="utf-8"))
        self.assertTrue(row["over_limit"])
        self.assertIn("أ ب ج || د ه و", row["text"])

    def test_chunk_ids_stable_and_revision_sensitive(self):
        path = self.root / "data.jsonl"
        export_jsonl_chunks(self.meta, self.chapters, path)
        before = path.read_bytes()
        export_jsonl_chunks(self.meta, self.chapters, path)
        self.assertEqual(path.read_bytes(), before)
        self.chapters[0].blocks[0].text += " تعديل"
        export_jsonl_chunks(self.meta, self.chapters, path)
        self.assertNotEqual(json.loads(before.splitlines()[0])["id"], json.loads(path.read_bytes().splitlines()[0])["id"])

    def test_book_identity_matches_formats(self):
        path = self.root / "data.jsonl"
        export_jsonl_chunks(self.meta, self.chapters, path)
        row = json.loads(path.read_bytes().splitlines()[0])
        epub = build_rtl_epub(self.meta, self.chapters, self.root / "book.epub")
        with ZipFile(epub) as archive:
            package = ET.fromstring(archive.read("EPUB/package.opf"))
        self.assertEqual(row["book_id"], package.find("o:metadata/dc:identifier", OPF).text)

    def test_markdown_round_trip(self):
        path = export_markdown(self.meta, self.chapters, self.root / "book.md")
        self.assertEqual(parse_markdown_book(path.read_text(encoding="utf-8")), (self.meta, self.chapters))

    def test_invalid_chunk_size(self):
        with self.assertRaises(ValueError):
            export_jsonl_chunks(self.meta, self.chapters, self.root / "bad.jsonl", max_words_per_chunk=0)

    def test_metadata_screen_boundary_and_unknown(self):
        self.assertEqual(check_public_domain_status(1955, current_year=2025)["status"], "within_configured_term")
        self.assertEqual(check_public_domain_status(1955, current_year=2026)["status"], "candidate_for_review")
        self.assertEqual(check_public_domain_status(None)["status"], "unknown")
        with self.assertRaises(ValueError):
            check_public_domain_status(3000, current_year=2026)

    def test_cli_end_to_end(self):
        source = self.root / "input.md"
        source.write_text(SAMPLE, encoding="utf-8")
        for command, suffix in (("build-epub", "epub"), ("export-jsonl", "jsonl"),
                                ("export-markdown", "md"), ("normalize", "txt")):
            output = self.root / ("out." + suffix)
            result = subprocess.run([sys.executable, "-m", "arabic_epub_toolkit", command,
                                     str(source), "-o", str(output)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(output.is_file())

    def test_cli_preserves_inputs_and_existing_outputs(self):
        source, output = self.root / "in.txt", self.root / "out.txt"
        source.write_text("نص", encoding="utf-8")
        output.write_text("previous", encoding="utf-8")
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main(["normalize", str(source), "-o", str(source), "--force"]), 2)
            self.assertEqual(main(["normalize", str(source), "-o", str(output)]), 2)
        self.assertEqual(source.read_text(encoding="utf-8"), "نص")
        self.assertEqual(output.read_text(encoding="utf-8"), "previous")

    def test_cli_errors_are_readable(self):
        with contextlib.redirect_stderr(io.StringIO()) as errors:
            self.assertEqual(main(["build-epub", str(self.root / "missing.md"), "-o", str(self.root / "out.epub")]), 2)
        self.assertIn("aet:", errors.getvalue())


if __name__ == "__main__":
    unittest.main()
