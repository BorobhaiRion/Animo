"""Reads what people give the app: a Markdown file, a text or a table. Finds its tables, chooses the right figure and works out what the numbers say.

All of this is done by the program. In a study, a language model with 8 billion parameters got 42 percent of the values of a chart right
(arXiv 2507.14819), so the AI never copies a number here.
"""

from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass, field

from markdown_it import MarkdownIt

from .planner import Storyboard

MOST = 300_000  # letters in a file
_CODE = re.compile(r"\b(id|nr|no|number|rank|#|index|code|zip|phone)\b\.?$", re.I)
_TOTAL = re.compile(r"^(total|sum|all|average|mean|overall|gesamt|summe|total general)\b", re.I)
_MONTH = r"(jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?( \d{2,4})?"
_TIME_CELL = re.compile(rf"(1[89]\d\d|20\d\d|21\d\d)([-/]\d{{1,2}}){{0,2}}|{_MONTH}|q[1-4]( \d{{2,4}})?|(\d{{4}} )?q[1-4]|(mon|tue|wed|thu|fri|sat|sun)[a-z]*|(week|day|year|month) \d+|\d{{1,2}}:\d\d|\d{{1,2}}[./]\d{{1,2}}[./]\d{{2,4}}", re.I)
_NUMBER = re.compile(r"^\s*([$€£¥])?\s*([+\-−–]?\d[\d,.\u202f\u00a0' ]*)\s*([$€£¥]|%|[a-zA-Zµ°²³/]{1,10})?\s*$")


@dataclass
class Table:
    title: str
    headers: list[str]
    rows: list[list[str]]

    def column(self, i: int) -> list[str]:
        return [row[i] for row in self.rows]


@dataclass
class Document:
    title: str = ""
    sections: list[tuple[str, str]] = field(default_factory=list)  # heading and text
    tables: list[Table] = field(default_factory=list)

    @property
    def words(self) -> int:
        return sum(len(text.split()) for _, text in self.sections)


def number(cell: str) -> tuple[float, str] | None:
    """The number in a cell and its unit: "€1,200" is (1200, "€"), "45 %" is (45, "%")."""
    if not (m := _NUMBER.match(cell.replace("**", ""))):
        return None
    digits = re.sub(r"[\s\u202f\u00a0']", "", m[2]).replace("−", "-").replace("–", "-")
    if "," in digits and "." in digits:  # the last sign is the one before the decimals
        digits = digits.replace(",", "") if digits.rfind(".") > digits.rfind(",") else digits.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"[+-]?\d{1,3}(,\d{3})+", digits) or digits.count(".") > 1:
        digits = digits.replace(",", "").replace(".", "")
    else:
        digits = digits.replace(",", ".")
    try:
        return float(digits), m[1] or m[3] or ""
    except ValueError:
        return None


def _plain(text: str) -> str:
    text = re.sub(r"!\[([^\]]*)\]\([^)]*\)", "", text)  # a picture cannot be opened from here
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"<[^>]{1,200}>", " ", text)
    return " ".join(re.sub(r"(\*\*|__|`|~~)|(?<!\w)[*_](?=\w)|(?<=\w)[*_](?!\w)", "", text).split())


def _tidy(title: str, rows: list[list[str]]) -> Table | None:
    rows = [[_plain(c) for c in row] for row in rows if any(c.strip() for c in row)]
    if len(rows) < 3 and not (len(rows) == 2 and len(rows[0]) >= 2) or len(rows[0]) < 2:
        return None
    wide = len(rows[0])
    return Table(title, rows[0], [(row + [""] * wide)[:wide] for row in rows[1:]])


def _loose_table(text: str, sure: bool = False) -> list[list[str]] | None:
    """Lines copied from a spreadsheet, or a CSV file."""
    lines = [line for line in text.splitlines() if line.strip()]
    for sign in ("\t", ";", ","):
        rows = list(csv.reader(io.StringIO("\n".join(lines)), delimiter=sign))
        if len(rows) >= 3 and len(rows[0]) >= 2 and len({len(r) for r in rows}) == 1 and (sure or sign == "\t" or sum(number(c) is not None for r in rows[1:] for c in r) >= len(rows) - 1):
            return rows
    return None


def read(text: str, name: str = "") -> Document:
    """The headings, texts and tables of a file."""
    text = text.replace("\r\n", "\n").replace("\ufeff", "")[:MOST]
    text = re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.S)  # settings at the top of a note
    label = re.sub(r"\.\w+$", "", name).replace("_", " ").replace("-", " ").strip()
    if rows := _loose_table(text, name.lower().endswith((".csv", ".tsv"))):
        table = _tidy(label, rows)
        return Document(label, [], [table] if table else [])
    doc, heading, body, before = Document(), "", [], ""
    tokens, i = MarkdownIt("commonmark").enable("table").parse(text), 0

    def close() -> None:
        if body:
            doc.sections.append((heading, " ".join(body)))
            body.clear()

    while i < len(tokens):
        t = tokens[i]
        if t.type == "heading_open":
            close()
            heading = _plain(tokens[i + 1].content)
            before = ""
            doc.title = doc.title or heading
            i += 2
        elif t.type == "table_open":
            rows: list[list[str]] = []
            while tokens[i].type != "table_close":
                if tokens[i].type == "tr_open":
                    rows.append([])
                elif tokens[i].type == "inline":
                    rows[-1].append(tokens[i].content)
                i += 1
            named = before if before.endswith(":") and len(before) < 90 or re.match(r"(table|tabelle|tab\.)\b", before, re.I) else ""
            if table := _tidy(re.sub(r"^(table|tabelle|tab\.) ?\d*[:.]? *", "", named, flags=re.I).rstrip(":") or heading or doc.title or label, rows):
                doc.tables.append(table)
        elif t.type == "inline" and (words := _plain(t.content)):
            body.append(words if words[-1:] in ".!?:" else f"{words}.")
            before = words
        i += 1
    close()
    doc.title = doc.title or label
    return doc


# -- what a table says ---------------------------------------------------------------

@dataclass
class View:
    """The part of a table that makes a figure."""
    kind: str  # bars, pie, trend, groups or table
    labels: list[str]
    series: dict[str, list[float]]
    unit: str
    left_out: int = 0


def _numbers(table: Table, i: int, rows: list[list[str]]) -> tuple[list[float], str] | None:
    found = [number(row[i]) for row in rows]
    if not found or any(f is None for f in found):
        return None
    head = re.search(r"\(([^)]{1,10})\)|\bin ([$€£¥%]|percent|\w{1,4})$", table.headers[i])
    units = {u for _, u in found if u}
    unit = units.pop() if len(units) == 1 else (head[1] or head[2]) if head and not units else ""
    return [v for v, _ in found], {"percent": "%"}.get(unit, unit)


def is_time(cells: list[str]) -> bool:
    return len(cells) > 1 and all(_TIME_CELL.fullmatch(c.strip()) for c in cells)


def view(table: Table, wish: str = "") -> View:
    """Which figure fits. The rules follow what the studies agree on: a line for time, bars to compare, a pie only for a few parts of a whole."""
    rows = [r for r in table.rows if not _TOTAL.match(r[0])]
    start = 1 if _CODE.search(table.headers[0]) and len(table.headers) > 2 and number(rows[0][1] if rows else "") is None else 0
    labels = [r[start] for r in rows]
    found = {table.headers[i]: got for i in range(start + 1, len(table.headers)) if not _CODE.search(table.headers[i]) and (got := _numbers(table, i, rows))}
    nothing = View("table", labels, {}, "")
    if len(rows) < 2 or not found or len({x.lower() for x in labels}) < len(labels) or any(not x for x in labels):
        return nothing
    asked = {h: got for h, got in found.items() if re.search(rf"\b{re.escape(_name(h).lower())}\b", wish.lower())}
    found = asked or found
    first = next(iter(found))
    unit = found[first][1]
    alike = {h: v for h, (v, u) in found.items() if u == unit}
    size = {h: max(map(abs, v)) or 1 for h, v in alike.items()}
    alike = {h: v for h, v in alike.items() if size[first] / 12 <= size[h] <= size[first] * 12}  # small bars beside huge ones cannot be read
    over = is_time(labels)
    if over and len(labels) >= 4:
        return View("trend", labels, {_name(h): v for h, v in list(alike.items())[:3]}, unit)
    if 2 <= len(alike) <= 3 and len(labels) <= 6:
        return View("groups", labels, {_name(h): v for h, v in alike.items()}, unit)
    values = found[first][0]
    if len(labels) <= 6 and min(values) > 0 and unit == "%" and 99 <= sum(values) <= 101 and not over:
        return View("pie", labels, {_name(first): values}, unit)
    left = 0
    if len(labels) > 8 and not over:  # the largest ones, and the sentence says so
        keep = sorted(sorted(range(len(values)), key=lambda i: -values[i])[:8])
        left, labels, values = len(labels) - 8, [labels[i] for i in keep], [values[i] for i in keep]
    return View("trend" if min(values) < 0 else "bars", labels, {_name(first): values}, unit, left) if not (min(values) < 0 and not over) else View("groups", labels, {_name(first): values}, unit, left)


def _name(header: str) -> str:
    return re.sub(r"\s*\([^)]{1,10}\)|\s+in [$€£¥%]$", "", header).strip() or header


_lower = True  # set by story


def say(value: float, unit: str) -> str:
    text = f"{value:,.0f}" if float(value).is_integer() else f"{value:,.2f}"
    text = text if unit and unit in "$£€¥" or "." not in text else text.rstrip("0")
    return f"{unit}{text}" if unit and unit in "$£€¥" else f"{text} percent" if unit == "%" else f"{text} {unit}".strip()


def _low(name: str) -> str:
    """A name in the middle of a sentence. "GDP" keeps its letters, and so do words of other languages, such as German nouns."""
    if not _lower:
        return name
    return name if name[1:2].isupper() or not name[:1].isalpha() else name[0].lower() + name[1:]


def findings(v: View) -> list[str]:
    """True sentences about the figure, the most important one first. Every number in them is worked out here."""
    if not v.series:
        return []
    names, (name, values) = list(v.series), next(iter(v.series.items()))
    top, low, what = max(range(len(values)), key=values.__getitem__), min(range(len(values)), key=values.__getitem__), _low(name)
    found = []
    if v.kind == "trend" and is_time(v.labels):
        swing = max(values) - min(values)
        if len(names) == 1 and 0 < top < len(values) - 1 and 0 < low < len(values) - 1 or len(names) == 1 and abs(values[-1] - values[0]) < swing / 4:  # up and down again: the ends say little
            for word, i in sorted((("highest", top), ("lowest", low)), key=lambda x: x[1]):
                if values.count(values[i]) == 1:
                    found.append(f"The {word} point is {v.labels[i]}, with {say(values[i], v.unit)}.")
            if found:
                return found
        for other in names[:2]:
            a, b = v.series[other][0], v.series[other][-1]
            change = f", {abs(b - a) / abs(a) * 100:.0f} percent {'more' if b > a else 'less'}" if a > 0 and b >= 0 and a != b and v.unit != "%" else ""
            found.append(f"{other} {'stayed at' if a == b else 'rose from' if b > a else 'fell from'} {say(a, v.unit)}{'' if a == b else f' in {v.labels[0]} to {say(b, v.unit)} in {v.labels[-1]}'}{change}.")
        if len(names) == 1 and values.count(values[top]) == 1 and 0 < top < len(values) - 1:
            found.append(f"The peak was {v.labels[top]}, with {say(values[top], v.unit)}.")
        elif len(names) == 1 and values.count(values[low]) == 1 and 0 < low < len(values) - 1:
            found.append(f"The lowest point was {v.labels[low]}, with {say(values[low], v.unit)}.")
        return found
    if len(names) > 1:
        gaps = [(abs(a - b), i) for i, (a, b) in enumerate(zip(v.series[names[0]], v.series[names[1]]))]
        i = max(gaps)[1]
        if values.count(values[top]) == 1:
            found.append(f"{v.labels[top]} has the highest {what}, with {say(values[top], v.unit)}.")
        if sum(g == gaps[i][0] for g, _ in gaps) == 1 and gaps[i][0]:
            found.append(f"The largest gap is at {v.labels[i]}: {say(v.series[names[0]][i], v.unit)} against {say(v.series[names[1]][i], v.unit)}.")
        return found
    whole = sum(values)
    if values.count(values[top]) == 1:
        share = f", {values[top] / whole * 100:.0f} percent of all" if v.kind == "bars" and not v.left_out and min(values) >= 0 and whole and v.unit != "%" and len(values) > 2 and _adds(name) else ""
        found.append(f"{v.labels[top]} has the {'most' if _adds(name) else 'highest'} {what}, with {say(values[top], v.unit)}{share}." if v.kind != "pie" else f"{v.labels[top]} is the largest part, with {say(values[top], v.unit)}.")
    if v.kind == "pie" and values.count(values[low]) == 1:
        found.append(f"{v.labels[low]} is the smallest part, with {say(values[low], v.unit)}.")
    elif values.count(values[low]) == 1 and len(values) > 2 and not v.left_out:
        times = values[top] / values[low] if values[low] > 0 else 0
        found.append(f"{v.labels[low]} has the {'least' if _adds(name) else 'lowest'}{f', about {times:.0f} times less' if 2 <= times < 100 and abs(times - round(times)) < 0.15 else f', with {say(values[low], v.unit)}'}.")
    return found


def _adds(name: str) -> bool:
    """Votes can be added up. Ages, prices and speeds cannot."""
    return bool(re.search(r"\b(sales|votes?|visitors|people|users|students|members|goals|points|wins|revenue|income|costs?|expenses|budget|hours|units|orders|customers|amount|count|sold|items|money|savings|spending)\b", name, re.I))


def chart(v: View, table: Table) -> dict:
    if v.kind in ("trend", "groups"):
        return {"kind": v.kind, "labels": v.labels, "series": [{"name": n, "values": x} for n, x in v.series.items()], "unit": v.unit}
    if v.kind == "table":
        return as_table(table)
    return {"kind": v.kind, "labels": v.labels, "values": next(iter(v.series.values())), "unit": v.unit}


def as_table(table: Table) -> dict:
    return {"kind": "table", "headers": table.headers[:5], "rows": [r[:5] for r in table.rows[:8]]}


def _step(text: str, picture: dict | None = None) -> dict:
    return {"new": [], "chart": picture, "say": text[:1].upper() + text[1:], "happens": []}


def story(table: Table, wish: str = "", seconds: int = 20, english: bool = True) -> Storyboard:
    """First the table, then the figure that fits, then what the numbers say."""
    global _lower
    _lower = english
    v, title = view(table, wish), (table.title or "The numbers")[:50]
    small = len(table.rows) <= 8 and len(table.headers) <= 5
    steps = []
    if v.kind == "table":
        more = f" These are the first 8 of {len(table.rows)} rows." if len(table.rows) > 8 else ""
        steps.append(_step(f"Here is the table: {title}.{more}", as_table(table)))
        steps += [_step(f"{row[0]}: " + ", ".join((f"{_low(h)} {c}" if len(table.headers) > 2 else c) for h, c in list(zip(table.headers, row))[1:4] if c.strip()) + ".") for row in table.rows[:2 if seconds <= 20 else 4]]
        return Storyboard(title, steps)
    if small and seconds >= 20:
        steps.append(_step(f"These are the numbers: {_low(title)}.", as_table(table)))
    names = " and ".join(_low(n) for n in v.series) if len(v.series) < 3 else "the numbers"
    left = f" These are the 8 largest of {len(v.labels) + v.left_out}." if v.left_out else ""
    over = "over time" if v.kind == "trend" and is_time(v.labels) else f"by {_low(_name(table.headers[0]))}" if number(table.headers[0]) is None and table.headers[0] else "compared"
    steps.append(_step(f"{names} {over}.{left}", chart(v, table)))
    steps += [_step(line) for line in findings(v)[:1 if seconds <= 10 else 3]]
    return Storyboard(title, steps, findings(v))


# -- which part of a file is meant -----------------------------------------------------

_DATA_WORDS = re.compile(r"\b(tables?|charts?|graphs?|figures?|numbers|data|diagram|plot|statistics|compare)\b", re.I)
_PLAIN_WISH = re.compile(r"\b(this|the|my) (document|file|text|note|notes|report|article|page)\b|\bmain idea\b|\bsummar", re.I)


def _words(text: str) -> set[str]:
    from .planner import _stems

    return _stems(text)


def choose(doc: Document, wish: str) -> tuple[str, Table | None]:
    """"data", "both" or "text", and the table that is meant."""
    said = _words(wish)
    rated = sorted(((len(said & _words(" ".join([t.title, *t.headers, *t.column(0)]))) + 0.5 * (view(t).kind != "table"), -i) for i, t in enumerate(doc.tables)), reverse=True)
    if not rated:
        return "text", None
    best, table = rated[0][0], doc.tables[-rated[0][1]]
    text = max((len(said & _words(f"{h} {body}")) for h, body in doc.sections), default=0)
    if doc.words < 40 or _DATA_WORDS.search(wish) or best >= 1 and best > text:
        return "data", table
    return ("both", table) if _PLAIN_WISH.search(wish) and view(table).kind != "table" else ("text", None)


def excerpt(doc: Document, wish: str, most: int = 2600) -> str:
    """The parts of the text that belong to the wish, in their own order and short enough for a small model."""
    said, general = _words(wish), bool(_PLAIN_WISH.search(wish))
    fit = [0 if general else len(said & _words(f"{h} {body}")) + 2 * len(said & _words(h)) for h, body in doc.sections]
    order = sorted((i for i in range(len(fit)) if fit[i] or not any(fit)), key=lambda i: (-fit[i], i))
    chosen, room = {}, most
    for i in order:
        heading, body = doc.sections[i]
        part = body[:min(room, most // 2 if len(doc.sections) > 1 else most)]
        if len(part) < len(body):
            part = part[:max(part.rfind(". ") + 1, 0)] or part
        if room < 80 or not part:
            break
        chosen[i] = f"{heading}: {part}" if heading and heading != doc.title else part
        room -= len(part)
    return "\n".join(chosen[i] for i in sorted(chosen))


_SHORTENED = re.compile(r"(?:^|\s|\()(?:[A-Z]|Mr|Mrs|Ms|Dr|St|No|ca|bzw|z\.B|e\.g|i\.e|etc)\.$")
_EXPLAINS = re.compile(r"\b(because|so|therefore|that is why|means|cause[sd]?|leads? to|is called|instead|most|only|if|when|weil|deshalb|darum|wenn|damit|sodass|nur)\b", re.I)
_ASIDE = re.compile(r"\b(prepared|written|published|edited|compiled|issued|printed) (by|in|on|at)\b|\bcopyright\b|©|all rights reserved|\bISBN\b|\bdoi\b|\bet al\b|\b(see|in) (figure|fig\.|table|section|chapter|appendix)\b|\bthis (paper|report|document|brochure|leaflet|article) (is|was|describes|presents|has)\b|\bcorresponding author\b|\b(welcome|hello|hi|please|click|subscribe|thanks?|licen[cs]e|copyright|my (friend|blog|favou?rite)|present:|date:)\b|^(see|note)\b|https?:|\?$", re.I)


def _terms(text: str) -> set[str]:
    """The words that carry the meaning, in any language: the longer ones, without their endings."""
    return {w[:6] for w in re.findall(r"[^\W\d_]{4,}", text.lower())} - {w[:6] for w in _ENGLISH}


def _sentences(text: str) -> list[str]:
    found: list[str] = []
    for part in re.split(r"(?<=[.!?…])\s+", text.strip()):
        if found and (_SHORTENED.search(found[-1]) or part[:1].islower()):  # "Dr. Meier" is not the end of a sentence
            found[-1] += f" {part}"
        elif part:
            found.append(part)
    return found


def candidates(doc: Document, wish: str = "", most: int = 36) -> list[tuple[str, str]]:
    """Whole sentences with their headings, without greetings, links and questions. In a long text, those about its main words and those that explain something."""
    rows = [(n, i, s.strip(), heading) for n, (heading, body) in enumerate(doc.sections) for i, s in enumerate(_sentences(body))]
    rows = [r for r in rows if 5 <= len(r[2].split()) <= 34 and r[2][-1:] in ".!…" and not _ASIDE.search(r[2])]
    if len(rows) > most:
        used: dict[str, int] = {}
        for _, _, s, _ in rows:
            for w in _terms(s):
                used[w] = used.get(w, 0) + 1
        title, said = _terms(doc.title), _terms("" if _PLAIN_WISH.search(wish) else wish)

        def worth(row: tuple) -> float:
            n, i, s, heading = row
            words = _terms(s)
            return (sum(min(used[w], 5) for w in words) / max(4, len(words)) ** 0.6 + 2 * len(words & title) + 10 * len(words & said) + 6 * len(_terms(heading) & said)
                    + 1.5 * bool(_EXPLAINS.search(s)) + 1.5 * (i == 0) + 2 * (1 - n / len(doc.sections)))
        rows = sorted(sorted(rows, key=worth, reverse=True)[:most])
    return [(heading, s) for _, _, s, heading in rows]


_ENGLISH = frozenset("the of and to in is are was for on with that this it as by from at be have has not or an which their they we you can more most than when how what each per".split())


def is_english(text: str) -> bool:
    words = re.findall(r"[^\W\d_]+", text.lower())[:400]
    return len(words) < 12 or sum(w in _ENGLISH for w in words) / len(words) > 0.12


def same_numbers(one: str, other: str) -> bool:
    """A sentence in another language may write 12,000 as 12.000, but it has to be the same number."""
    digits = lambda text: sorted(re.sub(r"\D", "", n) for n in re.findall(r"\d[\d.,\u00a0\u202f ]*\d|\d", text))  # noqa: E731
    return digits(one) == digits(other)


def missing(said: list[str], board: Storyboard) -> list[str]:
    """The points of a text that a plan does not talk about."""
    told = _terms(" ".join(s["say"] for s in board.steps))
    return [p for p in said if len(_terms(p) & told) < max(1, min(3, len(_terms(p)) // 3))]


def with_figure(board: Storyboard, table: Table, wish: str, english: bool = True) -> Storyboard:
    """An explanation that ends with the figure that belongs to it."""
    figure = [s for s in story(table, wish, english=english).steps if not s["chart"] or s["chart"]["kind"] != "table"][:2]
    return Storyboard(board.title, [*board.steps[:4], *figure], board.facts, board.seconds)


def ideas(doc: Document) -> list[dict]:
    """What a video about this file could show, to click on."""
    found = [{"text": f"Show the table “{t.title}”" if t.title else "Show the table", "kind": view(t).kind} for t in doc.tables[:3]]
    if doc.words >= 40:
        found.insert(0, {"text": "Explain the main idea of this document", "kind": "text"})
        found += [{"text": f"Explain “{h}”", "kind": "text"} for h, body in doc.sections if h and h != doc.title and len(body.split()) >= 25][:3]
    return found[:5]
