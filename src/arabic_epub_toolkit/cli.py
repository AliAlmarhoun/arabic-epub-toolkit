"""Command-line interface; every operation stays on the local device."""

import argparse
import json
from pathlib import Path
import sys
from xml.etree.ElementTree import ParseError

from . import __version__
from .compliance import check_public_domain_status
from .epub_builder import build_rtl_epub
from .exporter import export_jsonl_chunks, export_markdown
from .normalizer import normalize_arabic
from .parser import parse_markdown_book


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="aet", description="Local Arabic EPUB and text toolkit")
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("build-epub", "export-jsonl", "export-markdown", "normalize"):
        command = commands.add_parser(name)
        command.add_argument("input", type=Path)
        command.add_argument("-o", "--output", required=True, type=Path)
        command.add_argument("--force", action="store_true", help="Replace an existing output")
        if name == "export-jsonl":
            command.add_argument("--max-words", type=int, default=200)
        if name == "normalize":
            command.add_argument("--keep-tashkeel", action="store_true")
            command.add_argument("--normalize-ta-marbuta", action="store_true")
    screen = commands.add_parser("check-pd", help="Metadata screening; does not establish copyright status")
    screen.add_argument("--death-year", type=int)
    screen.add_argument("--current-year", type=int)
    screen.add_argument("--term-years", type=int, default=70)
    args = parser.parse_args(argv)
    try:
        if args.command == "check-pd":
            print(json.dumps(check_public_domain_status(args.death_year, current_year=args.current_year,
                             term_years=args.term_years), ensure_ascii=False, indent=2))
            return 0
        if args.input.resolve() == args.output.resolve():
            raise ValueError("Input and output must be different files")
        if args.output.exists() and not args.force:
            raise ValueError("Output already exists; choose another path or use --force")
        content = args.input.read_text(encoding="utf-8-sig")
        if args.command == "normalize":
            result = normalize_arabic(content, strip_tashkeel=not args.keep_tashkeel,
                                      normalize_ta_marbuta=args.normalize_ta_marbuta)
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(result, encoding="utf-8")
        else:
            meta, chapters = parse_markdown_book(content)
            if args.command == "build-epub":
                build_rtl_epub(meta, chapters, args.output)
            elif args.command == "export-markdown":
                export_markdown(meta, chapters, args.output)
            else:
                export_jsonl_chunks(meta, chapters, args.output, max_words_per_chunk=args.max_words)
        print("Wrote " + str(args.output))
        return 0
    except (OSError, UnicodeError, ValueError, ParseError) as error:
        print(f"aet: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
