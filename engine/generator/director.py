"""Turns a storyboard into a scene. The stage in clawkit does the layout, and the coding model draws what has no drawing yet.

The scene is ordinary, readable Python, so words, ratio and style can be changed later without any model.
"""

from __future__ import annotations

import ast
import re
import textwrap
from collections.abc import Callable
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path

from clawkit_words import SIZES, colour_in, drawing_for, find, is_known, is_shape

from .llm import ROOT
from .planner import Storyboard
from .process import Cancel

_FOLDER = ROOT / "prompts/artist"


def _example() -> list[dict]:
    messages = [{"role": "system", "content": (_FOLDER / "system.md").read_text("utf-8").strip()}]
    for block in re.split(r"^Draw: ", (_FOLDER / "example.md").read_text("utf-8"), flags=re.M)[1:]:
        wish, code = block.split("\n", 1)
        messages += [{"role": "user", "content": f"Draw: {wish.strip()}"}, {"role": "assistant", "content": code.strip()}]
    return messages


START = _example()
_NUMBER = r"\d+(?:\.\d+)?"
_DIRECTIONS = {"", "left", "right", "around", "round", "itself", "on its axis", "around itself", "clockwise", "counterclockwise", "around its axis", "to the right", "to the left"}  # the Earth turns, but into nothing
_PLACES = {"left", "right", "middle", "center", "top", "bottom", "top left", "top right", "bottom left", "bottom right", "outside", "away", "up", "down", "screen", "stage"}


@dataclass
class Drawing:
    name: str
    wish: str
    source: str  # a function without parameters
    still: Path | None = None  # what it looks like


@dataclass
class Scene:
    board: Storyboard
    drawings: dict[str, Drawing] = field(default_factory=dict)  # by what was asked for
    chosen: dict[str, str] = field(default_factory=dict)  # a ready drawing that comes close to what was asked for
    cards: set[str] = field(default_factory=set)  # nobody could draw it, so its name stands on a card
    photos: dict[str, str] = field(default_factory=dict)  # the user's own pictures: name and "head" or "picture"

    def code(self) -> str:
        functions = "\n\n\n".join(d.source for d in self.drawings.values())
        body = [f"self.title({self.board.title!r})", "s = self.stage"]
        chart = False
        for number, step in enumerate(self.board.steps, 1):
            body += ["", f"# {number}. {' '.join(step['say'].split())}", *(["self.next_step()"] if number > 1 else []), *self._step(step)]
            if chart and not step["new"] and not step["chart"] and (numbers := re.findall(_NUMBER, step["say"])):  # the same chart as before
                body.append(f"s.point_out({', '.join(map(repr, dict.fromkeys(numbers)))})")
            chart = bool(step["chart"]) or chart and not step["new"]
        return "\n".join(["from clawkit import *", "", *([functions, ""] if functions else []), "", "class Video(ClawScene):", "    def construct(self):",
                          *(f"        {line}" if line else "" for line in body)]) + "\n"

    def _step(self, step: dict) -> list[str]:
        lines = []
        before = [h for h in step["happens"] if h["does"] in ("leaves", "turns")]  # they make the new picture
        after = [h for h in step["happens"] if h not in before]
        lines += [self._act(h) for h in before if h["does"] == "leaves"]
        for new in step["new"]:
            unclear = new["draw"] in self.chosen or is_shape(new["draw"]) and not _is_plain(new["name"])
            if unclear and not new["words"].strip():  # it only comes close, or it is only a dot, so people have to be told what it is
                new = {**new, "words": new["name"][:1].upper() + new["name"][1:]}
            words = "" if new["draw"] in self.cards else new["words"].strip()  # a card already says it
            if part := _FRACTION.fullmatch(new["words"].strip()):
                lines.append(f"s.add({new['name']!r}, equal_parts({part[2]}, filled={part[1]}), at={new['at']!r}, size='large', words={words!r})")
                continue
            options = "".join(f", {key}={value!r}" for key, value in (("at", new["at"]), ("size", new["size"]), ("words", words)) if value)
            lines.append(f"s.add({new['name']!r}, {self._picture(new['draw'], new['words'] or new['name'])}{options}{f', count={new["count"]}' if new['count'] > 1 else ''})")
        if step["new"]:
            lines.append("s.show()")
        lines += [self._act(h) for h in before if h["does"] == "turns"]
        if step["chart"]:
            lines.append(self._chart(step["chart"]))
        lines.append(f"self.say({step['say']!r})")
        return [*lines, *(self._act(h) for h in after)]

    def _picture(self, wish: str, name: str = "") -> str:
        if own := self.photos.get(wish.lower()):
            return f"{'stick_figure' if own == 'head' else 'picture'}({wish.lower()!r})"
        if wish in self.cards:
            return f"s.card({(name or wish)[:1].upper() + (name or wish)[1:]!r})"
        return f"{self.drawings[wish].name}()" if wish in self.drawings else repr(self.chosen.get(wish, wish))

    def _act(self, h: dict) -> str:
        who, to, thing = repr(h["who"]), repr(h["to"]), h["with"].strip()
        return {"moves": f"s.move({who}, {to})", "flows": f"s.flow({who}, {to}{f', {thing!r}' if thing else ''})", "points": f"s.connect({who}, {to})",
                "turns": f"s.turn({who}, {self._picture(h['to'])})", "connects": f"s.connect_all({who})", "grows": f"s.grow({who})", "shrinks": f"s.shrink({who})",
                "glows": f"s.glow({who})", "shakes": f"s.shake({who})", "spins": f"s.spin({who})", "leaves": f"s.leave({who})"}[h["does"]]

    @staticmethod
    def _chart(c: dict) -> str:
        if c["kind"] in ("bars", "pie"):
            data = dict(zip(c["labels"], c["values"]))
            return f"s.board({c['kind']}({data!r}))"
        if c["kind"] == "line":
            return f"s.board(points({[tuple(p) for p in c['points']]!r}, {c['x']!r}, {c['y']!r}))"
        if c["kind"] == "parts":
            return f"s.board(equal_parts({c['count']}{f', label={c["label"]!r}' if c['label'] else ''}))"
        return f"s.board(formula({c['latex']!r}))"


_COORDINATES = re.compile(r"\(\s*(-?\d+(?:\.\d+)?)\s*[,;]\s*(-?\d+(?:\.\d+)?)\s*\)")


_FRACTION = re.compile(r"(1?\d) ?/ ?([2-9]|1[0-6])")  # "3/4" is a circle with 3 of its 4 parts in colour


def _is_plain(name: str) -> bool:
    """A thing called "dot", "number 4" or "point a" needs no label that says so."""
    return is_shape(name) or name.split()[0].lower() in _TOO_GENERAL or re.sub(r"[\d_ ]+$", "", name.lower()) in _TOO_GENERAL


def _points_on_paper(steps: list[dict]) -> list[dict]:
    """Two dots called (1, 2) and (3, 6) say nothing. On axes they show how far they are apart, so they become a chart that stays."""
    result, gone = [], set()
    for step in steps:
        found = {n["name"].lower(): m for n in step["new"] if (m := _COORDINATES.search(f'{n["words"]} {n["draw"]} {n["name"]}'))}
        if len(found) >= 2 and not step["chart"]:
            gone |= set(found)
            places = sorted({(float(m[1]), float(m[2])) for m in found.values()})
            if len({x for x, _ in places}) == len(places):  # a line cannot go straight up here
                step = {**step, "chart": {"kind": "line", "points": [list(p) for p in places], "x": "", "y": ""}, "new": [], "happens": []}
        if gone:
            step = {**step, "happens": [h for h in step["happens"] if not {h["who"].lower(), h["to"].lower()} & gone]}
        result.append(step)
    return result


_COUNTS = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty")
_SIGNS = {"plus": "+", "+": "+", "minus": "-", "-": "-", "−": "-", "times": "\\times", "×": "\\times", "*": "\\times", "÷": "\\div", "/": "\\div", "divided by": "\\div"}
_SUM = re.compile(rf"(?<![\w.]){_NUMBER}(?:,?\s*(?:then |and )?(?:divided by|plus|minus|times|[+−×*÷/]|(?<=\s)-(?=\s))\s*{_NUMBER})+(?![\w]|\.\d)", re.I)
_DIVIDE = re.compile(rf"\bdivid(?:e|es|ing) ({_NUMBER}) by ({_NUMBER})", re.I)


_BETWEEN = re.compile(r"\b([a-z]+) (?:is|are|moves?|pass(?:es)?|stands?|sits?|comes?|goes|lies|slides?|gets|stays)\b[a-z ]{0,25}?\bbetween (?:the )?([a-z]+) and (?:the )?([a-z]+)")
_ACROSS = {"right": "left of", "left": "right of", "top": "below", "above": "below", "bottom": "above", "below": "above"}


def _as_said(steps: list[dict]) -> list[dict]:
    """If the text says that the Moon is between the Earth and the Sun, it has to stand there. Planners often write the right
    words and then name a wrong place, and the checker does not notice."""
    place: dict[str, str] = {}
    done = []
    for step in steps:
        fresh = {n["name"].lower(): n["at"].lower() for n in step["new"]}
        place.update(fresh)

        def pick(word: str) -> str | None:
            word = "earth" if word in ("us", "you") else re.sub(r"s$", "", word)
            return next((n for n in (*fresh, *place) if re.sub(r"s$", "", n.split()[-1]) == word), None)

        for n in step["new"]:  # the full moon is opposite the Sun, so it stands on the other side of the Earth
            far = re.match(r"(?:on the )?opposite (?:side )?(?:of |from |to )?(?:the )?([a-z]+)", n["at"].lower())
            centre = next((c for c, at in place.items() if at in ("center", "centre", "middle") and c != n["name"].lower()), None)
            if far and centre and (other := pick(far[1])) and (side := next((_ACROSS[w] for w in _ACROSS if w in place[other]), None)):
                place[n["name"].lower()] = f"{side} {centre}"
        step = {**step, "new": [{**n, "at": place[n["name"].lower()]} if "opposite" in n["at"].lower() else n for n in step["new"]]}
        said = _BETWEEN.search(step["say"].lower())
        who, one, two = map(pick, said.groups()) if said else (None, None, None)
        if who and one and two and len({who, one, two}) == 3:
            goal, moved = f"between {one} and {two}", {}
            if who in fresh:
                moved[who] = goal
            else:  # the Earth is there already, so the newcomer goes to the other side of it
                for late, other in ((one, two), (two, one)):
                    where = place[other]
                    if late in fresh and other not in fresh and (who in where or not any(n in where for n in place)):
                        if side := next((_ACROSS[w] for w in _ACROSS if w in where), None):
                            moved[late] = f"{side} {who}"
            place.update(moved)
            step = {**step, "new": [{**n, "at": moved.get(n["name"].lower(), n["at"])} for n in step["new"]],
                    "happens": [{**h, "to": goal} if h["does"] == "moves" and h["who"].lower() == who and who not in fresh else h for h in step["happens"]]}
        done.append(step)
    return done


def _orbits(steps: list[dict]) -> list[dict]:
    """A line around the Earth is a ring that is larger than the Earth, and not a line across it."""
    size = {}
    result = []
    for step in steps:
        new = []
        for n in step["new"]:
            size[n["name"].lower()] = SIZES.get(n["size"], 2.0) if isinstance(n["size"], str) else n["size"]
            host = re.match(r"around (?:the )?(.+)", n["at"].lower().strip())
            if host and host[1] in size and is_shape(n["draw"]) and re.search(r"line|circle|ring|ellipse|oval", n["draw"].lower()):
                n = {**n, "draw": f"{colour_in(n['draw']) or 'grey'} ring circle", "size": round(2.3 * size[host[1]], 2), "count": 1}
            new.append(n)
        result.append({**step, "new": new})
    return result


def _start_elsewhere(steps: list[dict]) -> list[dict]:
    """Somebody who comes on and moves to where they already stand would not move at all. So they start at the side."""
    def begin(step: dict) -> dict:
        goals = {h["who"].lower(): h["to"].lower().strip() for h in step["happens"] if h["does"] == "moves"}
        taken = " ".join(n["at"].lower() for n in step["new"])
        side = next((s for s in ("right", "left", "top") if s not in taken), None)
        return {**step, "new": [{**n, "at": side} if side and goals.get(n["name"].lower()) == n["at"].lower().strip() else n for n in step["new"]]}
    return [begin(s) for s in steps]


def _digits(say: str) -> str:
    """The same sentence with 5 instead of five."""
    return re.sub(r"\b[a-z]+\b", lambda m: str(_COUNTS.index(m[0].lower())) if m[0].lower() in _COUNTS else m[0], say, flags=re.I)


def forgotten_result(board: Storyboard) -> str | None:
    """Planners write down the right calculation and then say a wrong result. So the last calculation among the facts is worked
    out here, and it is returned if the last number in the video is another one."""
    done = [c[0] for fact in board.facts if (c := calculation(fact))]
    if not done or "approx" in done[-1]:
        return None
    result = done[-1].split("= ")[-1]
    for step in reversed(board.steps):
        if own := calculation(step["say"]):
            return None if own[0].split("= ")[-1] == result else done[-1]
        if numbers := re.findall(_NUMBER, f'{_digits(step["say"])} {step["chart"] or ""}'):
            return None if result.lstrip("-") in {f"{float(n):.10g}" for n in numbers} else done[-1]
    return None


def calculation(say: str) -> tuple[str, str] | None:
    """ "Add 4 plus 8 plus 9." shows 4 + 8 + 9 = 21. The result is worked out here, so it is right. Returns the formula and its last sign."""
    found = [m for m in _SUM.finditer(_DIVIDE.sub(r"\1 ÷ \2", _digits(say))) if "/" not in m[0]]  # 1/2 is a number, and so is a date
    if len(found) != 1:
        return None
    parts = [p.strip() for p in re.split(rf"({_NUMBER})", found[0][0]) if p.strip()]
    signs = [_SIGNS.get(re.sub(r"^(,|then|and|\s)+", "", p.lower())) for p in parts[1::2]]
    if None in signs or {"\\times", "\\div"} & set(signs) and {"+", "-"} & set(signs):  # what comes first would need brackets
        return None
    total = Fraction(parts[0])
    for sign, number in zip(signs, map(Fraction, parts[2::2])):
        if sign == "\\div" and not number:
            return None
        total = {"+": total + number, "-": total - number, "\\times": total * number, "\\div": total / number if number else total}[sign]
    short = f"{float(total):.10g}"
    equal, short = ("=", short) if len(short) < 9 and Fraction(short) == total else ("\\approx", f"{float(total):.3g}")
    if "e" in short:
        return None
    left = parts[0] + "".join(f" {sign} {number}" for sign, number in zip(signs, parts[2::2]))
    return f"{left} {equal} {short}", signs[-1]


def _keep_the_chart(steps: list[dict]) -> list[dict]:
    """An arrow or a line that should only point at the chart would take its place, so it is left out and the chart stays."""
    result, chart, dropped = [], False, set()
    for step in steps:
        if chart and step["new"] and not step["chart"] and all(is_shape(n["draw"]) for n in step["new"]):
            dropped |= {n["name"].lower() for n in step["new"]}
            step = {**step, "new": []}
        if dropped:
            step = {**step, "happens": [h for h in step["happens"] if not {h["who"].lower(), h["to"].lower()} & dropped]}
        chart = bool(step["chart"]) or chart and not step["new"]
        result.append(step)
    return result


def _show_calculations(steps: list[dict]) -> list[dict]:
    """A caption with a calculation is hard to follow while nothing on the stage has to do with it, so the calculation is written there."""
    result, graph, written, only_shapes = [], False, "", True
    for step in steps:
        found = calculation(step["say"])
        only_numbers = all(is_shape(n["draw"]) or not re.search(r"[a-z]{3}", n["draw"], re.I) or re.search(r"number|formula|equation|sum|calculation|sign|symbol", n["draw"], re.I) for n in step["new"])
        only_shapes = only_shapes and only_numbers  # balls that stand for numbers may fly around, but that explains no calculation
        empty = only_shapes or bool(step["new"]) or not any(h["does"] in ("moves", "flows", "turns", "connects") for h in step["happens"])
        if found and result and not step["chart"] and only_numbers and empty and not (graph and found[1] != "\\div"):
            step = {**step, "chart": {"kind": "formula", "latex": found[0]}, "new": [], "happens": []}
        elif written and step["new"] and only_numbers and not step["chart"] and set(re.findall(_NUMBER, step["say"])) <= set(re.findall(_NUMBER, written)):
            step = {**step, "new": [], "happens": []}  # the formula already says it
        written = step["chart"].get("latex", "") if step["chart"] else "" if step["new"] else written
        graph = step["chart"]["kind"] == "line" if step["chart"] else graph and not step["new"]
        result.append(step)
    return result


_LENGTH = re.compile(rf"^\D{{0,12}}?({_NUMBER})\s*(mm|cm|m|km|inch(?:es)?|feet|ft|met(?:er|re)s?|centimet(?:er|re)s?)\.?$", re.I)
_BIGGEST = 3.2


_EQUAL_PARTS = re.compile(rf"\b({_NUMBER}) equal (?:\w+ )?(?:parts?|slices?|pieces?|shares?|sections?)\b", re.I)


def _show_equal_parts(steps: list[dict]) -> list[dict]:
    """ "We cut the circle into four equal parts" shows a circle cut into four, and how much is in each part."""
    result, whole, plain = [], None, True
    for step in steps:
        for n in step["new"]:
            plain = plain and (is_shape(n["draw"]) or bool(re.search(r"circle|cake|pizza|pie\b", n["draw"], re.I)))
            whole = float(n["words"]) if re.fullmatch(_NUMBER, n["words"].strip()) and whole is None else whole
        found = _EQUAL_PARTS.search(_digits(step["say"]))
        cut = plain or bool(re.search(r"circle|cake|pizza|pie\b", step["say"], re.I))
        if found and cut and result and not step["chart"] and 2 <= float(found[1]) <= 16:
            each = whole / float(found[1]) if whole else 0
            step = {**step, "chart": {"kind": "parts", "count": int(float(found[1])), "label": f"{each:g}" if each and each == round(each, 1) else ""}, "new": [], "happens": []}
        result.append(step)
    return result


def _true_sizes(steps: list[dict]) -> list[dict]:
    """A plant of 14 cm is drawn almost three times as high as one of 5 cm. And "the plant" is one plant, whatever number the planner gave it."""
    said = " ".join(s["say"].lower() for s in steps)
    measured: dict[tuple, list[float]] = {}
    for n in (n for s in steps for n in s["new"]):
        if m := _LENGTH.match(n["words"].strip()):
            measured.setdefault((n["draw"].lower(), m[2].lower()), []).append(float(m[1]))
    same = {key: max(values) for key, values in measured.items() if len(set(values)) > 1 and min(values) * 12 > max(values) > 0}
    result, fixed = [], set()
    for step in steps:
        new = []
        for n in step["new"]:
            name, count = n["name"].lower(), n["count"]
            if count > 1 and name not in _TOO_GENERAL and not re.search(rf"\b({count}|{_COUNTS[count] if count < len(_COUNTS) else count})\b", said) and re.search(rf"\b(a|an|the|one|this) (\w+ )?{re.escape(name)}\b", said):
                n = {**n, "count": 1}
            if (m := _LENGTH.match(n["words"].strip())) and (highest := same.get((n["draw"].lower(), m[2].lower()))):
                n = {**n, "size": round(_BIGGEST * float(m[1]) / highest, 2)}
                fixed.add(name)
            if is_shape(n["draw"]) and re.fullmatch(_NUMBER, n["words"].strip()):  # a circle for 9 is not twice as big as one for 8
                n = {**n, "size": "medium"}
            new.append(n)
        result.append({**step, "new": new, "happens": [h for h in step["happens"] if h["does"] not in ("grows", "shrinks") or h["who"].lower() not in fixed]})
    return result


def named(thing: dict) -> str | None:
    """What to draw if only the name of a thing says it: a "green strip" called "plant" is a green plant."""
    name = re.sub(r"[\d_]+", " ", thing["name"]).strip().lower()
    if not name or name.split()[-1] in _TOO_GENERAL or not drawing_for(name):
        return None
    return " ".join(filter(None, [colour_in(thing["draw"]), name]))


_TOO_GENERAL = frozenset("box ball dot point line circle square group number answer sum result energy power light heat sound time day night water air "
                         "part parts piece item thing cold hot warm cool big small old new left right heavy first second third fast slow full empty".split())


_KINDS = frozenset("planet person man woman animal vehicle machine building object thing food drink plant tool device".split())


def _by_name(steps: list[dict], photos: dict[str, str]) -> list[dict]:
    """A short description that fits no drawing, or only a plain shape, is replaced by the name of the thing. A long one is for the artist."""
    known: dict[str, str] = {}  # what a label has said about a description before

    def better(n: dict) -> dict:
        wish = n["draw"].lower()
        if wish in known:
            return {**n, "draw": known[wish]}
        label = n["words"].lower().strip()
        if wish not in photos and len(label.split()) > 1 and find(label, exact=True) and wish.split()[-1:] == label.split()[-1:]:
            known[wish] = label
            return {**n, "draw": label}  # a grey plate called "Tectonic plate" is none to eat from
        if n["count"] > 1 and drawing_for(wish) == "wind-face":  # a crowd of blowing faces is no air
            return {**n, "draw": f"{colour_in(wish) or 'blue'} dot"}
        if wish not in photos and wish.split()[-1:] and wish.split()[-1] in _KINDS and wish.split()[-1] not in n["name"].lower() and named(n):
            return {**n, "draw": named(n)}  # the Earth is not any planet, and a farmer not any person
        if wish in ("water", "blue water", "liquid") and re.search(r"\b(rain|snow|cloud|steam|ice)", n["name"].lower()) and named(n):
            return {**n, "draw": named(n)}  # rain is no pool
        plain = is_shape(wish) or "liquid" in wish  # honey is no "golden liquid" if there is a honey pot
        if wish in photos or n["count"] > 1 or len(wish.split()) > 3 or is_known(wish) and not plain:
            return n
        return {**n, "draw": named(n) or n["draw"]}
    inside = {m[1] for s in steps for n in s["new"] if (m := re.match(r"(?:inside|in|within) (?:the )?(.+)", n["at"].lower().strip()))}
    body = {n["name"] for s in steps for n in s["new"] if n["name"].lower() in inside and n["draw"].lower() not in photos
            and drawing_for(n["draw"]) in ("person", "man", "woman", "child", "boy", "girl")}  # these are faces, and cells are not in a face
    steps = [{**s, "new": [{**n, "draw": "human body"} if n["name"] in body else n for n in s["new"]]} for s in steps]
    return [{**s, "new": [better(n) for n in s["new"]]} for s in steps]


def _each_of_them(step: dict, there: set[str]) -> dict:
    """Three things called "box" that leave one after the other are box, box 2 and box 3."""
    count: dict[tuple, int] = {}
    acts = []
    for h in step["happens"]:
        key = (h["who"].lower(), h["does"], h["to"])
        count[key] = count.get(key, 0) + 1
        if count[key] > 1:
            if (name := f"{key[0]} {count[key]}") not in there:
                continue  # the same thing twice
            h = {**h, "who": name}
        acts.append(h)
    return {**step, "happens": acts}


def _call(words: str, latest: dict[str, str]) -> str:
    """ "left of tower" with the name that the tower really has."""
    for name, now in latest.items():
        if name != now and re.search(rf"\b{re.escape(name)}$", words.strip(), re.I):
            return re.sub(rf"\b{re.escape(name)}$", now, words.strip(), flags=re.I)
    return words


def motion(step: dict) -> str:
    """What moves in a step, in words, because a still picture cannot show it."""
    said = {"flows": "{with} travel from {who} to {to}", "moves": "{who} moves to {to}", "points": "an arrow goes from {who} to {to}", "turns": "{who} turns into {to}", "spins": "{who} spins", "connects": "lines connect all {who}",
            "grows": "{who} grows", "shrinks": "{who} shrinks", "leaves": "{who} leaves"}
    return "; ".join(said[h["does"]].format(**{**h, "with": h["with"] or "dots"}) for h in step["happens"] if h["does"] in said)


def cast(board: Storyboard, photos: dict[str, str] | None = None) -> Storyboard:
    """Planners sometimes let something act that never came on the stage. Then it comes on by itself, right before.
    The user's own pictures are always there, because people added them on purpose."""
    board = Storyboard(board.title, _show_calculations(_keep_the_chart(_show_equal_parts(_true_sizes(_by_name(_points_on_paper(_orbits(_start_elsewhere(_as_said(board.steps)))), photos or {}))))), board.facts, board.seconds)
    there: set[str] = set()
    before: dict[str, dict] = {}  # everybody who has been on the stage
    travelling: set[str] = set()  # what flies from one to another
    latest: dict[str, str] = {}  # of two towers, "tower" is the one that came last
    steps = []
    drawn = {n["draw"].lower() for s in board.steps for n in s["new"]}
    if left_out := [name for name in photos or {} if name not in drawn]:
        first = board.steps[0]
        extra = [{"name": name, "draw": name, "at": "left", "size": "large", "words": "", "count": 1} for name in left_out]
        board = Storyboard(board.title, [{**first, "new": [n for n in first["new"] if n["name"].lower() not in left_out] + extra}, *board.steps[1:]], board.facts, board.seconds)
    for step in board.steps:
        new, back = [], []
        for n in step["new"]:
            name, number = n["name"].lower(), 2
            if name in there & before.keys() and name not in {m["name"] for m in new} and all(before[name][k] == n[k] for k in ("draw", "words", "count")):
                back.append({"who": name, "does": "moves", "to": n["at"], "with": ""})  # the same bee again, now at the hive
                continue
            while name in there:  # molecules in the water and molecules in the ice are two things
                name, number = f'{n["name"].lower()} {number}', number + 1
            there.add(name)
            new.append(before.setdefault(name, {**n, "name": name, "at": _call(n["at"], latest)}))
        latest = {name: now for name, now in latest.items() if now in there}
        came = [n["name"].lower() for n in step["new"]]
        latest.update({name: new_name for name in set(came) if came.count(name) == 1 and (new_name := next((n["name"] for n in new if re.fullmatch(rf"{re.escape(name)}( \d+)?", n["name"])), None))})
        step = {**step, "happens": [{**h, **{key: _call(h[key], latest) for key in ("who", "to")}} for h in step["happens"]]}
        step = {**step, "happens": [{**h, "does": "spins", "to": ""} if h["does"] == "turns" and (h["to"].lower().strip() in _DIRECTIONS or h["to"].lower() == h["who"].lower()) else h for h in step["happens"]]}
        step = _each_of_them({**step, "happens": [*back, *step["happens"]]}, there)
        travelling |= {h["with"].lower().strip() for h in step["happens"]} - {""}
        step = {**step, "happens": [h for h in step["happens"] if h["who"].lower() in there or h["who"].lower().strip() not in travelling]}  # rays that fly from the Sun are no thing of their own
        for h in step["happens"]:
            if h["does"] == "leaves":  # nobody comes only to go
                continue
            asked = [h["who"], *([h["to"]] if h["does"] in ("flows", "points") else [])]
            for name in (re.sub(r"^(above|below|under|over|on|inside|in|next to|left of|right of|to|the|top of) ", "", x.lower().strip()) for x in asked):
                if name and name not in _PLACES and not any(name in t or t in name for t in there) and len(new) < 5:
                    again = next((n for t, n in before.items() if name in t or t in name), None)  # they left for a chart, for example
                    new.append(again or {"name": name, "draw": name, "at": "middle", "size": "medium", "words": "", "count": 1})
                    there.add(new[-1]["name"])
            if h["does"] == "turns" and h["to"]:
                there.add(h["to"].lower())
        arrived = {n["name"] for n in new}
        acts = [{**h, "does": "leaves", "to": ""} if h["does"] == "turns" and h["to"].lower() in there & before.keys() and h["to"].lower() != h["who"].lower() else h  # the rainbow is there already
                for h in step["happens"] if h["does"] != "leaves" or h["who"].lower() not in arrived]
        gone = {h["who"].lower() for h in acts if h["does"] == "leaves"}
        if gone and not new and not step["chart"] and not there - gone:  # an empty stage explains nothing, so the last ones stay
            acts = [h for h in acts if h["does"] != "leaves"]
        else:
            there -= gone
        if step["chart"]:  # it takes the whole stage
            there.clear()
        steps.append({**step, "new": new, "happens": acts})
    return Storyboard(board.title, steps, board.facts, board.seconds)


def reworded(board: dict, words: dict[str, str]) -> dict:
    """The plan after the user has changed words in the video, so that a later change starts from them."""
    def new(value):
        if isinstance(value, dict):
            return {k: new(v) if k not in ("name", "who", "draw", "at") else v for k, v in value.items()}
        return [new(v) for v in value] if isinstance(value, list) else words.get(value, value) if isinstance(value, str) else value
    return new(board)


def wishes(board: Storyboard, is_known: Callable[[str], bool]) -> list[str]:
    """What an artist has to draw, because there is no ready drawing for it."""
    asked = [n["draw"] for s in board.steps for n in s["new"]] + [h["to"] for s in board.steps for h in s["happens"] if h["does"] == "turns"]
    return [w for w in dict.fromkeys(asked) if w.strip() and not is_known(w)]


class NoDrawing(ValueError):
    """The answer is not a drawing."""


def read_drawing(reply: str, name: str) -> str:
    """The function from the model's answer, with its own name."""
    blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)(?:```|\Z)", reply, flags=re.S)
    source = textwrap.dedent(max(blocks, key=len) if blocks else reply).strip()
    try:
        tree = ast.parse(source)
    except SyntaxError as error:
        raise NoDrawing(f"SyntaxError: {error.msg}") from None
    functions = [n for n in tree.body if isinstance(n, ast.FunctionDef)]
    if functions:
        chosen = next((f for f in functions if f.name == "drawing"), functions[-1])
        text = ast.get_source_segment(source, chosen)
        others = [ast.get_source_segment(source, f) for f in functions if f is not chosen]
        text = re.sub(r"def \w+\([^)]*\)", f"def {name}()", text, count=1)
        head, rest = text.split("\n", 1) if "\n" in text else (text, "    return VGroup()")
        return "\n".join([head, *(textwrap.indent(o, "    ") for o in others), rest])
    lines = [ast.get_source_segment(source, n) for n in tree.body if not isinstance(n, (ast.Import, ast.ImportFrom))]
    last = next((t.id for n in reversed(tree.body) if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name)), None)
    if not last:
        raise NoDrawing("Reply with one function: def drawing(): … return VGroup(...)")
    return f"def {name}():\n" + textwrap.indent("\n".join([*lines, f"return VGroup({last})"]), "    ")


def draw(artist, wish: str, name: str, question: str, check: Callable[[str], dict], seed: int = 0, cancel: Cancel | None = None) -> Drawing | None:
    """One drawing by the coding model, tested alone. It has one short try, because a card with a name is better than a long wait."""
    messages = [*START, {"role": "user", "content": f"Draw: {wish}\n(for a video about: {question})"}]
    reply = artist.chat(messages, seed=seed, temperature=0.3, max_tokens=380, cancel=cancel)
    try:
        source = read_drawing(reply.text, name)
    except NoDrawing:
        return None
    found = check(f"from clawkit import *\n\n{source}\n\nclass Video(ClawScene):\n    def construct(self):\n"
                  f"        self.stage.add('it', {name}(), size='huge')\n        self.stage.show()\n        self.say('.')\n")  # no words, because the viewer would read them
    return Drawing(name, wish, source, next((Path(file) for file, _ in found.get("stills", [])), None)) if found["ok"] else None
