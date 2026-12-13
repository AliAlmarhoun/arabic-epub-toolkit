"""Keep reading text intact; normalize only a separate search representation."""

import html
import re
import unicodedata

_MARKS = re.compile("[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06dc\u06df-\u06e4\u06e7-\u06e8\u06ea-\u06ed]")
_ALEF = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا"})
# URLs, Latin phrases, versions, and ASCII numbers form isolated LTR spans.
_LTR = re.compile(r"https?://[^\s<>]+|[A-Za-z0-9]+(?:[ ._/@:+%?=&~#\-][A-Za-z0-9]+)*")


def repair_presentation_forms(text: str) -> str:
    """Expand Arabic compatibility glyphs without NFKC-changing unrelated text."""
    return "".join(
        unicodedata.normalize("NFKC", char)
        if 0xFB50 <= ord(char) <= 0xFDFF or 0xFE70 <= ord(char) <= 0xFEFF
        else char
        for char in text
    )


def normalize_arabic(text: str, *, strip_tashkeel: bool = True,
                     strip_tatweel: bool = True, normalize_alef: bool = True,
                     normalize_yaa: bool = True, normalize_ta_marbuta: bool = False) -> str:
    """Lossy search normalization. Do not replace the original reading text."""
    text = repair_presentation_forms(text)
    if strip_tashkeel:
        text = _MARKS.sub("", text)
    if strip_tatweel:
        text = text.replace("ـ", "")
    if normalize_alef:
        text = text.translate(_ALEF)
    if normalize_yaa:
        text = text.replace("ى", "ي")
    if normalize_ta_marbuta:
        text = text.replace("ة", "ه")
    return text


def isolate_ltr_runs(text: str) -> str:
    """Return escaped XHTML, isolating embedded Latin tokens in RTL prose.

    Input is plain text, never HTML. Arabic shaping is left to the reading system.
    """
    parts = []
    position = 0
    for match in _LTR.finditer(text):
        parts.append(html.escape(text[position:match.start()]))
        parts.append('<bdi dir="ltr">' + html.escape(match.group()) + '</bdi>')
        position = match.end()
    parts.append(html.escape(text[position:]))
    return "".join(parts)
