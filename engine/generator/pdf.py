"""The text and the tables of a PDF file, as Markdown. It runs in a process of its own with limits, because a broken file may never end.

    python -I pdf.py file.pdf result.md
"""

from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

PAGES = 120
_END = re.compile(r"^(\d+\.?\s*)?(references|bibliography|works cited|literatur(verzeichnis)?|acknowledge?ments?|appendix.*|index)$", re.I)
_NUMBERED = re.compile(r"^(\d+(\.\d+)*\.?|[IVX]+\.)\s+[A-ZÄÖÜ]\S.{2,70}$")


def _lines(page) -> list[tuple[str, float]]:
    """Every line with the size of its letters."""
    found: list[list] = []

    def see(text, _cm, tm, _font, size):
        if not text:
            return
        size = abs(size * (tm[3] or tm[0] or 1)) if size else 0
        for i, piece in enumerate(text.split("\n")):
            if i or not found:
                found.append(["", Counter()])
            found[-1][0] += piece
            found[-1][1][round(size, 1)] += len(piece.strip())
    page.extract_text(visitor_text=see)
    return [(" ".join(t.split()), max(s, key=lambda k: s[k]) if s else 0) for t, s in found if t.strip()]


def _tables(page) -> list[list[list[str]]]:
    """Rows whose cells stand below each other. In the picture of the page, wide gaps separate them."""
    try:
        lines = page.extract_text(extraction_mode="layout").split("\n")
    except Exception:  # noqa: BLE001 - some pages cannot be laid out, and then there is no table
        return []
    found, rows = [], []
    for line in [*lines, ""]:
        cells = [c.strip() for c in re.split(r"\s{2,}", line.strip()) if c.strip()]
        numbers = sum(bool(re.fullmatch(r"[-+(]?[$€£]?\s?\d[\d.,\s]*\s?[%)€$]?", c)) for c in cells)
        if 2 <= len(cells) <= 7 and all(len(c) <= 40 for c in cells) and (not rows or len(cells) == len(rows[0])) and (numbers or not rows):
            rows.append(cells)
        elif line.strip() or len(rows) >= 3:
            if len(rows) >= 3:
                found.append(rows)
            rows = [cells] if 2 <= len(cells) <= 7 and all(len(c) <= 40 for c in cells) else []
    return found


def to_markdown(file: Path) -> str:
    from pypdf import PdfReader

    reader = PdfReader(file)
    if reader.is_encrypted and not reader.decrypt(""):
        raise PermissionError("locked")
    pages = reader.pages[:PAGES]
    texts = [_lines(p) for p in pages]
    sizes = Counter()
    for lines in texts:
        for text, size in lines:
            sizes[size] += len(text)
    usual = sizes.most_common(1)[0][0] if sizes else 0
    bare = lambda text: re.sub(r"\d+", "#", text.lower())  # noqa: E731 - "Page 3" and "Page 4" are the same line
    often = Counter(b for lines in texts for b in {bare(t) for t, _ in lines[:2] + lines[-2:]})
    out: list[str] = []
    title = " ".join(str((reader.metadata or {}).get("/Title") or "").split())
    title = "" if len(title) < 4 or re.search(r"\.(docx?|pdf|indd|tex)$|^(microsoft word|untitled)", title, re.I) else title[:110]
    largest = max((s for _, s in texts[0]), default=0) if texts else 0
    if largest > usual * (1.3 if title else 1.15):  # what stands large on the first page is better than what the program that made the file wrote
        title = " ".join(t for t, s in texts[0] if s >= largest * 0.97)[:110]
    if title:
        out.append(f"# {title}\n")
    paragraph = ""

    def close() -> None:
        nonlocal paragraph
        if paragraph.strip():
            out.append(paragraph.strip() + "\n")
        paragraph = ""

    for number, (page, lines) in enumerate(zip(pages, texts)):
        tables = _tables(page)
        in_table = {re.sub(r"\s", "", "".join(row)) for rows in tables for row in rows} | {re.sub(r"\s", "", c) for rows in tables for row in rows for c in row}
        def write_tables() -> None:
            close()
            cell = lambda c: c.replace("|", "/")  # noqa: E731
            for rows in tables:
                out.append("\n".join(["| " + " | ".join(map(cell, rows[0])) + " |", "|" + " --- |" * len(rows[0]), *("| " + " | ".join(map(cell, r)) + " |" for r in rows[1:])]) + "\n")
            tables.clear()

        for text, size in lines:
            tight = re.sub(r"\s", "", text)
            if tight in in_table:
                write_tables()  # where they stand on the page
                continue
            if often[bare(text)] >= max(2, len(pages) * 0.4) or re.fullmatch(r"(page )?\d{1,4}( of \d+)?|\W+", text, re.I) or number == 0 and title and text in title:
                continue
            heading = len(text) <= 90 and text[-1] not in ".,;:" and (size > usual * 1.12 or bool(_NUMBERED.match(text)))
            if heading and _END.match(text) and number >= len(pages) * 0.4:
                write_tables()
                return "\n".join(out)
            if heading:
                close()
                out.append(f"## {re.sub(r'^[0-9.]+ +', '', text)}\n")
                continue
            if re.match(r"[•▪●◦–‣*-]\s+\S", text):
                close()
                text = re.sub(r"^[•▪●◦–‣*-]\s+", "", text)
            paragraph = paragraph[:-1] + text if re.search(r"[a-zäöü]-$", paragraph) and text[:1].islower() else f"{paragraph} {text}"
            if text[-1] in ".!?" and len(text) < 45:
                close()
        write_tables()
    close()
    return "\n".join(out)


if __name__ == "__main__":
    try:
        Path(sys.argv[2]).write_text(to_markdown(Path(sys.argv[1])), "utf-8")
    except PermissionError:
        sys.exit(3)
