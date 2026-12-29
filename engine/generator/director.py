"""Turns a storyboard into a scene. The stage in clawkit does the layout, and the coding model draws what has no drawing yet.

The scene is ordinary, readable Python, so words, ratio and style can be changed later without any model.
"""

from __future__ import annotations

import ast
import re
import textwrap
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from fractions import Fraction
from pathlib import Path

from clawkit_words import _STATES, COLOURS, SIZES, colour_in, drawing_for, find, is_known, is_shape, meant, scenery_for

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
_PLACES = {"air", "everywhere", "all directions", "the right", "the left", "upwards", "downwards", "left", "right", "middle", "center", "top", "bottom", "top left", "top right", "bottom left", "bottom right", "outside", "away", "up", "down", "screen", "stage"}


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
        how = self.board.how
        body = [*([f"self.pace({how['pace']})"] if how.get("pace", 1.0) != 1.0 else []), *([f"self.labels({how['labels']})"] if how.get("labels") is False else []), f"self.title({self.board.title!r})", "s = self.stage"]
        if any(h["does"] == "moves" and h["to"].lower().strip() in ("top", "bottom", "up", "down") for s in self.board.steps for h in s["happens"]):
            body.append("s.free_fall = True")
        if any(h["does"] == "moves" and h["to"].lower().strip() in ("left", "right", "to the left", "to the right") for s in self.board.steps for h in s["happens"]):
            body.append("s.free_way = True")
        chart = pale = False
        for number, step in enumerate(self.board.steps, 1):
            lines = self._step(step)
            about = [] if step["chart"] or chart and not step["new"] else self._about(number - 1)
            if number > 1 and (about or pale) and not step["chart"]:
                at = next((i for i, line in enumerate(lines) if line.startswith("self.say(")), 0)
                lines.insert(at, f"s.focus({', '.join(map(repr, about))})")
            pale = bool(about) and number > 1 and not step["chart"]
            body += ["", f"# {number}. {' '.join(step['say'].split())}", *(["self.next_step()"] if number > 1 else []), *lines]
            if chart and not step["new"] and not step["chart"] and (numbers := re.findall(_NUMBER, step["say"])):  # the same chart as before
                body.append(f"s.point_out({', '.join(map(repr, dict.fromkeys(numbers)))})")
            chart = bool(step["chart"]) or chart and not step["new"]
        return "\n".join(["from clawkit import *", "", *([functions, ""] if functions else []), "", "class Video(ClawScene):", "    def construct(self):",
                          *(f"        {line}" if line else "" for line in body)]) + "\n"

    def _about(self, number: int) -> list[str]:
        """The things on the stage that a step is about: they come, they act, or the sentence names them. Empty if it is about none or all of them."""
        step, there = self.board.steps[number], []
        for s in self.board.steps[:number + 1]:
            there = [] if s["chart"] else [*there, *(n["name"].lower() for n in s["new"])]
            gone = {h["who"].lower() for h in s["happens"] if h["does"] == "leaves"}
            there = [n for n in there if n not in gone]
        labels = {n["name"].lower(): n["words"].lower() for s in self.board.steps for n in s["new"]}
        named = lambda name: any(w and re.search(rf"\b{re.escape(re.sub(r'[ 0-9]+$', '', w))}(e?s)?\b", step["say"], re.I) for w in (name, labels.get(name, "")))  # noqa: E731
        acting = {h[k].lower().strip() for h in step["happens"] for k in ("who", "to")}
        about = [n for n in there if n in {m["name"].lower() for m in step["new"]} or n in acting or any(n in a.split() for a in acting) or named(n)]
        return about if len(about) < len(there) else []

    def _step(self, step: dict) -> list[str]:
        lines = []
        if step["chart"]:  # the formula is the chart, and not one more thing beside it
            step = {**step, "new": [n for n in step["new"] if not _is_text(n)]}
        step = {**step, "happens": [h for h in step["happens"] if h["does"] != "leaves" or not h["to"].strip()]}  # bees that leave the flower are still there
        step = {**step, "happens": [h for h in step["happens"] if h["does"] != "turns" or h["to"] not in self.cards]}  # a door does not turn into the word "open"
        before = [h for h in step["happens"] if h["does"] in ("leaves", "turns")]  # they make the new picture
        after = [h for h in step["happens"] if h not in before]
        names = {n["name"].lower() for s in self.board.steps for n in s["new"] if n["draw"] not in self.cards}
        if len(step["new"]) > 1 or step is not self.board.steps[0] and names:  # a card that says "Grid" or "Gap" explains nothing
            step = {**step, "new": [n for n in step["new"] if n["draw"] not in self.cards or not _NOTHING.fullmatch(re.sub(r"[\W\d_]+", "", n["words"] or n["name"]).lower())]}
        within = re.compile(r"(?:inside|in|within|on|in front of|front of|on top of) (?:the )?(.+)")
        lines += [self._act(h) for h in before if h["does"] == "leaves"]
        for new in step["new"]:
            if new["draw"] in self.cards and (host := within.fullmatch(new["at"].lower().strip())) and host[1] in names:  # words inside a small thing cannot be read
                new = {**new, "at": f"right of {host[1]}"}
                after.insert(0, {"who": new["name"], "does": "points", "to": host[1], "with": ""})
            unclear = new["draw"] in self.chosen or is_shape(new["draw"]) and not _is_plain(new["name"])
            if unclear and not new["words"].strip():  # it only comes close, or it is only a dot, so people have to be told what it is
                new = {**new, "words": new["name"][:1].upper() + new["name"][1:]}
            words = "" if new["draw"] in self.cards else new["words"].strip()  # a card already says it
            if part := _FRACTION.fullmatch(new["words"].strip()):
                lines.append(f"s.add({new['name']!r}, equal_parts({part[2]}, filled={part[1]}), at={new['at']!r}, size='large', words={words!r})")
                continue
            if drawing_for(new["draw"]) in ("alarm-clock", "mantelpiece-clock") and (time := _TIME.fullmatch(new["words"].strip())):  # the hands show what the label says
                lines.append(f"s.add({new['name']!r}, clock({time[1]!r}), at={new['at']!r}, size={new['size'] or 'medium'!r}, words={words!r})")
                continue
            if _is_text(new) and 0 < len(new["words"].strip()) <= 40:
                size = "small" if new["size"] in ("tiny", "small") or len(new["words"].strip()) > 5 else "medium"
                lines.append(f"s.add({new['name']!r}, s.number({new['words'].strip()!r}), at={new['at']!r}, size={size!r})")
                continue
            options = "".join(f", {key}={value!r}" for key, value in (("at", new["at"]), ("size", new["size"]), ("words", words)) if value)
            lines.append(f"s.add({new['name']!r}, {self._picture(new['draw'], new['words'] or new['name'])}{options}{f', count={new["count"]}' if new['count'] > 1 and new['draw'] not in self.cards else ''})")
        if step["new"]:
            lines.append("s.show()")
        lines += [self._act(h) for h in before if h["does"] == "turns"]
        if step["chart"]:
            lines.append(self._chart(step["chart"]))
        lines.append(f"self.say({step['say']!r})")
        return [*lines, *self._acts(after)]

    def _acts(self, acts: list[dict]) -> list[str]:
        """What happens after each other. Several things that go to the same side go at the same time: two balls fall together."""
        lines, waiting = [], []
        for h in [*acts, None]:
            if h and h["does"] == "moves" and (not waiting or waiting[0]["to"] == h["to"]):
                waiting.append(h)
                continue
            if waiting:
                who = [w["who"] for w in waiting]
                lines.append(f"s.move({who if len(who) > 1 else who[0]!r}, {waiting[0]['to']!r})")
            waiting = [h] if h and h["does"] == "moves" else []
            if h and h["does"] != "moves":
                lines.append(self._act(h))
        return lines

    def _picture(self, wish: str, name: str = "") -> str:
        if own := self.photos.get(wish.lower()):
            return f"{'stick_figure' if own == 'head' else 'picture'}({wish.lower()!r})"
        if wish in self.cards:
            return f"s.card({(name or wish)[:1].upper() + (name or wish)[1:]!r})"
        return f"{self.drawings[wish].name}()" if wish in self.drawings else repr(self.chosen.get(wish, wish))

    def _act(self, h: dict) -> str:
        who, to, thing = repr(h["who"]), repr(h["to"]), h["with"].strip()
        return {"moves": f"s.move({who}, {to})", "flows": f"s.flow({who}, {to}{f', {thing!r}' if thing else ''})", "points": f"s.connect({who}, {to})",
                "turns": f"s.paint({who}, {to})" if h["to"].lower().strip() in COLOURS else f"s.turn({who}, {self._picture(h['to'])})", "connects": f"s.connect({who}, {to})" if h["to"].strip() else f"s.connect_all({who})", "grows": f"s.grow({who})", "shrinks": f"s.shrink({who})",
                "glows": f"s.glow({who})", "shakes": f"s.shake({who})", "spins": f"s.spin({who})", "leaves": f"s.leave({who})", "lights": f"s.light_up({who})"}[h["does"]]

    @staticmethod
    def _chart(c: dict) -> str:
        if c["kind"] in ("bars", "pie"):
            data = dict(zip(c["labels"], c["values"]))
            return f"s.board({c['kind']}({data!r}{f', unit={c["unit"]!r}' if c['kind'] == 'bars' and c.get('unit') else ''}))"
        if c["kind"] in ("trend", "groups"):
            series = {line["name"]: [*line["values"], *[line["values"][-1]] * len(c["labels"])][:len(c["labels"])] for line in c["series"]}  # one value for each label
            return f"s.board({c['kind']}({c['labels']!r}, {series!r}{f', unit={c["unit"]!r}' if c.get('unit') else ''}))"
        if c["kind"] == "table":
            return f"s.board(table({c['headers']!r}, {c['rows']!r}))"
        if c["kind"] == "line":
            return f"s.board(points({[tuple(p) for p in c['points']]!r}, {c['x']!r}, {c['y']!r}))"
        if c["kind"] == "timeline":
            return f"s.board(timeline({[(e['when'], e['what']) for e in c['events']]!r}))"
        if c["kind"] == "grid":
            return f"s.board(grid({c['rows']}, {c['columns']}))"
        if c["kind"] == "show":
            return f"s.board({c['part']}({', '.join(f'{key}={value!r}' for key, value in c['with'].items())}))"
        if c["kind"] == "loop":
            names, draws, sends = ([p[key] for p in c["places"]] for key in ("name", "draw", "sends"))
            return f"s.board(round_trip({names!r}, draws={draws!r}, carries={sends!r}))"
        if c["kind"] == "pressure":
            a, b = c["left"], c["right"]
            return f"s.board(two_sides({a['name']!r}, {b['name']!r}, push={(a['push'], b['push'])!r}, wall={c['wall']!r}, draws={(a['draw'], b['draw'])!r}{', open=True' if c['open'] else ''}))"
        if c["kind"] == "parts":
            return f"s.board(equal_parts({c['count']}{f', label={c["label"]!r}' if c['label'] else ''}))"
        return f"s.board(formula({c['latex']!r}))"


_COORDINATES = re.compile(r"\(\s*(-?\d+(?:\.\d+)?)\s*[,;]\s*(-?\d+(?:\.\d+)?)\s*\)")


_FRACTION = re.compile(r"(1?\d) ?/ ?([2-9]|1[0-6])")  # "3/4" is a circle with 3 of its 4 parts in colour


_TIME = re.compile(r"((?:[01]?\d|2[0-3])[:.][0-5]\d)(?: ?(?:am|pm|a\.m\.|p\.m\.|o'clock))?", re.I)
_NOTHING = re.compile(r"(simple)?(grid|gap|background|area|darkarea|marker|chart|diagram|symbol|div|space|scene|half|side|part|screen)s?")


def _is_text(new: dict) -> bool:
    """Words or a number that people should read, and no drawing."""
    draw = new["draw"].lower().strip()
    return bool(re.search(r"\b(numbers?|digits?|text|letters?|words?|title|sentence|caption|formula|equation|calculation|label)\b", draw)) or bool(re.fullmatch(r"[\W\d_]*\d[\W\d_]*", draw)) or draw.strip("'\" ") == new["words"].lower().strip() != "" and not is_known(draw) and " " in draw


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
            elif host and host[1] in size and n["count"] == 1:  # the Earth on its way around the Sun does not stand in the Sun
                n = {**n, "at": f"right of {host[1]}"}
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


_HIGHLIGHT = re.compile(r"\b(highlight\w*|glow|marker|spotlight)\b", re.I)
_MOST = re.compile(r"\b(highlight\w*|most|highest|longest|largest|biggest|tallest|best|winner|wins|least|lowest|smallest|shortest|driest|wettest|hottest|coldest|warmest|fastest|slowest|cheapest|heaviest|lightest|fewest)\b", re.I)
_BAR = re.compile(r"\b(bars?|columns?)\b", re.I)


def _real_bars(steps: list[dict]) -> list[dict]:
    """Three things drawn as "bar" and called Monday, Tuesday and Wednesday are one bar chart, if the numbers are known.
    A picture of some other chart before it only confuses, and "Bar tue" is Tuesday."""
    spoken = re.findall(r"[A-Za-z]+", " ".join(s["say"] for s in steps))
    result, gone = [], set()

    def label(name: str) -> str:
        name = " ".join(_BAR.sub(" ", name).replace("_", " ").split()) or name
        name = next((w for w in spoken if len(name) == 3 and len(w) > 3 and w.lower().startswith(name.lower())), name)
        return f"{name[:1].upper()}{name[1:]}"

    def amount(n: dict, say: str) -> float | None:
        after = re.search(rf"\b{re.escape(label(n['words'] or n['name']))}\b\D{{0,12}}?({_NUMBER})", say, re.I)
        found = re.search(_NUMBER, n["words"]) or after and re.search(_NUMBER, after[1])
        return float(found[0]) if found else None

    for step in steps:
        bars = [n for n in step["new"] if _BAR.fullmatch(n["draw"].split()[-1] if n["draw"].split() else "")]
        values = [amount(n, step["say"]) for n in bars]
        if None in values and any(n["count"] > 1 for n in bars):  # "count" was the only place left for the number
            values = [float(n["count"]) for n in bars]
        if len(bars) >= 2 and len(bars) == len(step["new"]) and None not in values and not step["chart"]:
            names = [label(re.sub(rf"\W*{_NUMBER}.*$", "", n["words"]) or n["name"]) for n in bars]
            gone |= {n["name"].lower() for n in bars}
            step = {**step, "chart": {"kind": "bars", "labels": names, "values": [int(v) if v == int(v) else v for v in values]}, "new": []}
        elif step["chart"] and step["chart"]["kind"] == "bars":
            step = {**step, "chart": {**step["chart"], "labels": [label(n) for n in step["chart"]["labels"]]}}
        result.append({**step, "happens": [h for h in step["happens"] if not {h["who"].lower(), h["to"].lower()} & gone]})
    for i, step in enumerate(result[1:], 1):
        before = result[i - 1]
        if step["chart"] and step["chart"]["kind"] == "bars" and before and not before["chart"] and before["new"] and all(drawing_for(n["draw"]) == "bar-chart" for n in before["new"]):
            result[i - 1] = None  # it only showed that a chart will come
    return [s for s in result if s]


def _light_up(steps: list[dict]) -> list[dict]:
    """ "Tuesday has the most hours" makes the bar of Tuesday stand out, while the chart stays."""
    result, labels, trip, table, lines = [], [], [], None, []
    moment = -1  # of a ready-made way to explain
    for step in steps:
        moment = 0 if (step["chart"] or {}).get("kind") == "show" else -1 if step["chart"] or step["new"] else moment + 1 if moment >= 0 else -1
        if moment >= 0:
            result.append({**step, "happens": [{"who": str(moment), "does": "lights", "to": "", "with": ""}]})
            continue
        trip = [p["name"] for p in step["chart"].get("places", [])] if step["chart"] else [] if step["new"] else trip
        if trip:  # the way that starts at the place the sentence names first, or all of it
            named_first = sorted((m.start(), name) for name in trip if (m := re.search(rf"\b{re.escape(name)}", step["say"], re.I)))
            whole = step["chart"] or not named_first
            result.append({**step, "happens": [{"who": "" if whole else named_first[0][1], "does": "lights", "to": "", "with": ""}]})
            continue
        if step["chart"]:
            labels = step["chart"]["labels"] if step["chart"]["kind"] in ("bars", "pie", "trend", "groups") else []
            lines = [s["name"] for s in step["chart"]["series"]] if step["chart"]["kind"] == "trend" else []
            table = step["chart"] if step["chart"]["kind"] == "table" else None
        elif step["new"]:
            labels, table, lines = [], None, []
        if table and not step["chart"]:  # the row that the sentence names, and the cell if it also names the column
            row = next((r[0] for r in table["rows"] if r[0] and re.search(rf"(?<!\w){re.escape(r[0])}(?!\w)", step["say"], re.I)), None)
            column = next((h for h, c in list(zip(table["headers"], next(r for r in table["rows"] if r[0] == row)))[1:] if re.search(rf"(?<!\w){re.escape(h)}(?!\w)", step["say"], re.I) and c and c in step["say"]), "") if row else ""
            if row:
                step = {**step, "happens": [{"who": f"{row}|{column}" if column else row, "does": "lights", "to": "", "with": ""}]}
            result.append(step)
            continue
        meant = [name for name in labels if re.search(rf"\b{re.escape(name)}\b", step["say"], re.I)]
        named = [name for name in lines if len(lines) > 1 and re.search(rf"\b{re.escape(name)}\b", step["say"], re.I)]
        if len(named) == 1:  # one of several lines through time
            step = {**step, "happens": [*step["happens"], {"who": named[0], "does": "lights", "to": "", "with": ""}]}
        elif len(meant) == 1 and (_MOST.search(step["say"]) or re.search(r"\bpeak|\bgap\b|\bpoint is\b", step["say"], re.I)):
            step = {**step, "happens": [*step["happens"], {"who": meant[0], "does": "lights", "to": "", "with": ""}]}
        result.append(step)
    return result


def _labels(chart: dict | None) -> set[str]:
    chart = chart or {}
    if chart.get("kind") == "pressure":
        return {chart[key]["name"].lower() for key in ("left", "right")} | {chart["wall"].lower()}
    if chart.get("kind") == "table":
        return {row[0].lower() for row in chart["rows"]}
    return {name.lower() for name in chart.get("labels") or [p["name"] for p in chart.get("places", [])]}


def _keep_the_chart(steps: list[dict]) -> list[dict]:
    """An arrow or a line that should only point at the chart would take its place, so it is left out and the chart stays."""
    result, chart, dropped, last = [], False, set(), None
    for step in steps:
        shown = step["chart"] or (last if not step["new"] or chart and all(n["name"].lower() in _labels(last) for n in step["new"]) else None)
        if shown and (again := {n["name"].lower() for n in step["new"]} & _labels(shown)):  # "June" is in the chart already
            step = {**step, "new": [n for n in step["new"] if n["name"].lower() not in again]}
        if shown:
            step = {**step, "happens": [h for h in step["happens"] if h["who"].lower() not in _labels(shown)]}
        if chart and step["chart"] and step["chart"] == last and not step["new"]:
            step = {**step, "chart": None}  # the same chart is not drawn again
        last = shown
        if chart and step["new"] and not step["chart"] and all(is_shape(n["draw"]) or _HIGHLIGHT.search(f'{n["name"]} {n["draw"]}') for n in step["new"]):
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


_GROUPS = (re.compile(rf"\b({_NUMBER}) (?:\w+ )?(?:groups?|rows?)\b.{{0,40}}?\b(?:of|has|have|with|containing|contains) ({_NUMBER})\b", re.I),
           re.compile(rf"\b({_NUMBER}) (?:\w+ )?(?:long|wide|high)\b.{{0,20}}?\b({_NUMBER}) (?:\w+ )?(?:long|wide|high)\b", re.I))


def _show_rows(steps: list[dict]) -> list[dict]:
    """ "7 groups of 8" and "4 rows with 6 squares each" are rows and columns of squares. Dots on a heap cannot be counted."""
    said = [_digits(s["say"]) for s in steps]
    pairs = [next(((int(float(m[1])), int(float(m[2]))) for p in _GROUPS if (m := p.search(text))), None) for text in said]
    sides = {frozenset(pair) for pair in pairs if pair}
    product = {a * b for a, b in filter(None, pairs)}
    if len(sides) != 1 or not all(2 <= n <= 14 for n in next(iter(sides))) or not any(re.search(rf"(?<![\d.]){p}(?!\.?\d)", text) for p in product for text in said):
        return steps  # only if the video really multiplies them
    rows, columns = next(pair for pair in pairs if pair)
    if re.search(r"long|wide", " ".join(said)) and rows > columns:
        rows, columns = columns, rows  # the long side lies down
    chart = {"kind": "grid", "rows": rows, "columns": columns}
    first = next(i for i, pair in enumerate(pairs) if pair)
    return [s if i < first or s["chart"] or calculation(s["say"]) else {**s, "chart": chart, "new": [], "happens": []} for i, s in enumerate(steps)]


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
            if count > 1 and name not in _TOO_GENERAL and not re.search(r"[^s]s$", n["draw"].lower()) and not re.search(rf"\b({count}|{_COUNTS[count] if count < len(_COUNTS) else count})\b", said) and re.search(rf"\b(a|an|the|one|this) (\w+ )?{re.escape(name)}\b", said):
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
                         "friend part parts piece item thing cold hot warm cool big small old new left right heavy first second third fast slow full empty".split())


_KINDS = frozenset("planet person man woman animal vehicle machine building object thing food drink plant tool device".split())


def _by_name(steps: list[dict], photos: dict[str, str]) -> list[dict]:
    """A short description that fits no drawing, or only a plain shape, is replaced by the name of the thing. A long one is for the artist."""
    known: dict[str, str] = {}  # what a label has said about a description before

    def better(n: dict) -> dict:
        wish = n["draw"].lower()
        if wish not in photos and (face := _feeling(n)):
            return {**n, "draw": face}
        if re.search(r"\bwav[ey]", wish) and is_shape(wish):  # waves of light or sound have nothing to do with surfing
            return n
        if wish in known:
            return {**n, "draw": known[wish]}
        label = n["words"].lower().strip()
        if wish not in photos and label == n["name"].lower().strip() and label not in _TOO_GENERAL and label not in wish and find(label, exact=True) == label != drawing_for(wish):
            return {**n, "draw": " ".join(filter(None, [colour_in(wish) if colour_in(wish) not in ("white", "grey", "brown") else "", label]))}  # popcorn is no "fluffy white cloud"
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
        few = n["count"] <= 5 and re.search(r"\b(circle|oval|ellipse|sphere)s?\b", wish)  # three red circles called "balloon" are balloons
        if wish in photos or n["count"] > 1 and not few or len(wish.split()) > 3 or is_known(wish) and not plain:
            return n
        return {**n, "draw": named(n) or n["draw"]}
    inside = {m[1] for s in steps for n in s["new"] if (m := re.match(r"(?:inside|in|within) (?:the )?(.+)", n["at"].lower().strip()))}
    body = {n["name"] for s in steps for n in s["new"] if n["name"].lower() in inside and n["draw"].lower() not in photos
            and drawing_for(n["draw"]) in ("person", "man", "woman", "child", "boy", "girl")}  # these are faces, and cells are not in a face
    steps = [{**s, "new": [{**n, "draw": "human body"} if n["name"] in body else n for n in s["new"]]} for s in steps]
    steps = _one_body(steps, photos)
    return [{**s, "new": [better(n) for n in s["new"]]} for s in steps]


_FACES = ("person", "man", "woman", "child", "boy", "girl")


def _one_body(steps: list[dict], photos: dict[str, str]) -> list[dict]:
    """ "You" and then "body" are the same person. A face on top of a second, small person would be strange, so the first one is shown with a body."""
    everybody = [n for s in steps for n in s["new"]]
    body = next((n for n in everybody if drawing_for(n["draw"]) == "person-standing" and n["name"].lower() in ("body", "human body", "your body", "human")), None)
    faces = [n for n in everybody if n is not body and n["draw"].lower() not in photos and (drawing_for(n["draw"]) in _FACES or drawing_for(n["draw"]) == "person-standing" and n["name"].lower() in ("you", "person", "me"))]
    if body is None or len(faces) != 1 or next(n for n in everybody if n is body or n is faces[0]) is body:
        return steps
    you, old = faces[0]["name"], re.compile(rf"\b{re.escape(body['name'])}$", re.I)
    call = lambda place: old.sub(you, place)  # noqa: E731
    return [{**s, "new": [{**n, "at": call(n["at"]), **({"draw": "human body", "size": "huge"} if n is faces[0] else {})} for n in s["new"] if n is not body],
             "happens": [{**h, "who": call(h["who"]), "to": call(h["to"])} for h in s["happens"]]} for s in steps]


def _likely_counts(steps: list[dict], prompt: str = "") -> list[dict]:
    """Twelve clocks for "2 hours" are wrong. Several of one thing need a reason: a number somebody says, a name in the plural, or dots."""
    said = _digits(" ".join([prompt, *(s["say"] for s in steps)]).lower())

    def likely(n: dict) -> bool:
        if _is_text(n):
            return n["count"] < 2
        plural = any(re.search(r"[^s]s$", w) for w in (n["name"].lower(), n["draw"].lower().split()[-1]))
        dots = re.search(r"\b(dot|drop|droplet|molecule|particle|atom|electron|cell|bubble)\b", n["draw"].lower()) and not re.search(r"\d", n["words"])  # ten dots called "0.2 days" would be a riddle
        few = n["count"] < 6 and re.search(r"\b(circle|ball|sphere|orb)\b", n["draw"].lower()) and not re.search(r"\d", n["words"])
        return n["count"] < 2 or plural or bool(dots) or bool(few) or bool(re.search(rf"\b{n['count']}\b", said))
    return [{**s, "new": [n if likely(n) else {**n, "count": 1} for n in s["new"]]} for s in steps]


_AMOUNT = re.compile(rf"^({_NUMBER}) ?([^\d\s].{{0,14}})?$|^([$€£])({_NUMBER})$")


def _compare_amounts(steps: list[dict]) -> list[dict]:
    """ "100 euros" on one arrow and "110 euros" on another one are two bars, because then people see which is more."""
    result, gone = [], set()
    for step in steps:
        found = {n["name"].lower(): m for n in step["new"] if (m := _AMOUNT.match(n["words"].strip())) and (is_shape(n["draw"]) or not is_known(n["draw"])) and "circle" not in n["draw"]}
        units = {m[2] or m[3] for m in found.values()}
        if len(found) >= 2 and len(found) == len(step["new"]) and units != {None} and len(units) == 1 and not step["chart"]:
            values = [float(m[1] or m[4]) for m in found.values()]
            step = {**step, "chart": {"kind": "bars", "labels": [f"{n[:1].upper()}{n[1:]}" for n in found], "values": [int(v) if v == int(v) else v for v in values]}, "new": [], "happens": []}
            gone |= set(found)
        if gone:
            step = {**step, "happens": [h for h in step["happens"] if not {h["who"].lower(), h["to"].lower()} & gone]}
        result.append(step)
    return result


def _wires(steps: list[dict]) -> list[dict]:
    """A wire between a battery and a bulb is a line that reaches both, and not a short line in the middle."""
    result, gone, starts = [], set(), {}  # a wire that begins somewhere, and will end at something that comes later
    first: dict[str, str] = {}
    for step in steps:
        new, acts = [], []
        for n in step["new"]:
            line = re.search(r"\b(wires?|cables?)\b", n["draw"].lower())
            begin = re.search(r"([\w ]+)$", re.sub(r"^(connect\w* to|attached to|from|at|on|next to|right of|left of|near|to|at end of|end of) (the )?", "", n["at"].lower().strip()))
            if line and begin and begin[1] in first and "between" not in n["at"].lower():
                starts[n["name"].lower()] = begin[1]
                continue
            if wire := next((w for w in starts if re.search(rf"\b{re.escape(w)}\b", n["at"].lower())), None):
                n = {**n, "at": "right" if first[starts[wire]].startswith("left") else f"right of {starts[wire]}"}
                acts.append({"who": starts[wire], "does": "points", "to": n["name"], "with": ""})
            first[n["name"].lower()] = n["at"].lower()
            ends = re.match(r"(?:in )?between (?:the )?(.+?) and (?:the )?(.+)$", n["at"].lower().strip())
            if ends and re.search(r"\b(wires?|cables?|lines?|strings?|ropes?)\b", n["draw"].lower()):
                gone.add(n["name"].lower())
                acts.append({"who": ends[1], "does": "points", "to": ends[2], "with": ""})
            else:
                new.append(n)
        step = {**step, "happens": [{**h, "to": "right"} if h["does"] == "flows" and h["to"].lower() in starts else {**h, "who": starts[h["who"].lower()]} if h["does"] == "flows" and h["who"].lower() in starts else h
                                    for h in step["happens"] if not (h["who"].lower() in starts and h["does"] != "flows") and not (h["to"].lower() in starts and h["does"] != "flows")]}
        result.append({**step, "new": new, "happens": [*acts, *(h for h in step["happens"] if not {h["who"].lower(), h["to"].lower()} & gone)]})
    return result


def _come_from_afar(steps: list[dict]) -> list[dict]:
    """A plane that will land on a runway must not start right above it, or nobody sees it land."""
    lands = {(h["who"].lower(), re.sub(r"^(on|onto|to|the|down to|next to) ", "", h["to"].lower().strip())) for s in steps for h in s["happens"] if h["does"] == "moves"}
    far = lambda n: (m := re.match(r"(?:above|over|on|near|next to) (?:the )?(.+)", n["at"].lower().strip())) and (n["name"].lower(), m[1]) in lands  # noqa: E731
    return [{**s, "new": [{**n, "at": "top left"} if far(n) else n for n in s["new"]]} for s in steps]


def _never_still(steps: list[dict]) -> list[dict]:
    """A step in which nothing happens at all shows once more what flowed before. The caption usually talks about that."""
    result, flows = [], []
    for step in steps:
        there_no_more = {h["who"].lower() for h in step["happens"] if h["does"] in ("leaves", "turns")}
        flows = [] if step["chart"] else [h for h in flows if not {h["who"].lower(), h["to"].lower()} & there_no_more]
        if not step["happens"] and not step["new"] and not step["chart"] and flows:
            step = {**step, "happens": flows[:3]}
        flows = [h for h in step["happens"] if h["does"] == "flows"] or flows
        result.append(step)
    return result


_FALLS = re.compile(r"\b(falls?|falling|drops? (?:down|to)|hits? the (?:ground|floor))\b", re.I)
_GROUND = re.compile(r"(the )?(ground|floor|earth's surface)", re.I)


def _really_fall(steps: list[dict]) -> list[dict]:
    """ "They fall and hit the ground" while two balls only glow in the air is wrong, so they fall. The ground is below them then."""
    at, falling, result = {}, set(), []
    for step in steps:
        if step["chart"]:
            at = {}
        at.update({n["name"].lower(): n["at"].lower() for n in step["new"]})
        moving = {h["who"].lower() for h in step["happens"] if h["does"] == "moves"}
        high = [h["who"] for h in step["happens"] if h["does"] in ("glows", "shakes", "flows") and re.match(r"(top|above|over)\b", at.get(h["who"].lower(), ""))]
        if _FALLS.search(step["say"]) and high and not moving and not step["chart"]:
            goal = next((f"on {name}" for name in at if _GROUND.fullmatch(name)), "bottom")
            step = {**step, "happens": [*({"who": who, "does": "moves", "to": goal, "with": ""} for who in dict.fromkeys(high)), *(h for h in step["happens"] if h["who"] not in high)]}
            falling.add(goal)
            at.update(dict.fromkeys(map(str.lower, high), goal))
        result.append(step)
    return [{**s, "new": [{**n, "at": "bottom"} if f"on {n['name'].lower()}" in falling else n for n in s["new"]]} for s in result]


def _really_rise(steps: list[dict]) -> list[dict]:
    """ "The balloons float up" while only dots leave them is wrong, so the balloons go up. If water vapour rises, the water stays."""
    high, result = set(), []
    for step in steps:
        goes_up = lambda who: re.search(rf"\b{re.escape(re.sub(r'[ 0-9]+$', '', who.lower()))}(s|es)? (\w+ly |then |now |all |slowly )?(floats?|flies|fly|rises?|drifts?|goes|go|moves?)\b( (up|away|into the (sky|air)))?", step["say"], re.I)  # noqa: B023, E731
        if not any(h["does"] == "moves" for h in step["happens"]) and not step["chart"]:
            up = [h["who"] for h in step["happens"] if h["does"] == "flows" and re.search(r"\b(top|up|sky|above|away)\b", h["to"], re.I) and (h["who"].lower() in high or goes_up(h["who"]))]
            step = {**step, "happens": [*({"who": who, "does": "moves", "to": "top", "with": ""} for who in dict.fromkeys(up) if who.lower() not in high), *(h for h in step["happens"] if h["who"] not in up)]}
            high |= {who.lower() for who in up}
        result.append(step)
    return result


_HITS = re.compile(r"\b(crash(?:es|ed)?(?: down)?(?: (?:into|on|onto|against))?|hits?|smash(?:es|ed)?(?: into)?|str(?:ikes?|uck)|slams?(?: into)?|bumps? into|collid(?:es?|ed) with)\b", re.I)


def _really_hit(steps: list[dict]) -> list[dict]:
    """ "The asteroid crashed into the Earth" while only dots fly over is wrong, so the asteroid goes there."""
    there: list[str] = []
    result = []
    for step in steps:
        there = [n["name"] for n in step["new"]] if step["chart"] else [*there, *(n["name"] for n in step["new"])]
        if (hit := _HITS.search(step["say"])) and not step["chart"] and not any(h["does"] in ("moves", "leaves") for h in step["happens"]):
            before, after = step["say"][:hit.start()], step["say"][hit.end():]
            seen = lambda name, text: re.search(rf"\b{re.escape(re.sub(r'[ 0-9]+$', '', name))}s?\b", text, re.I)  # noqa: E731
            who, to = next((n for n in there if seen(n, before)), None), next((n for n in there if seen(n, after)), None)
            if who and to and who != to:
                step = {**step, "happens": [{"who": who, "does": "moves", "to": to, "with": ""}, *(h for h in step["happens"] if h["who"] != who), {"who": to, "does": "shakes", "to": "", "with": ""}][:3]}
        result.append(step)
    return result


_MEET = re.compile(r"\b(towards? each other|(meet|stop|collide|crash)\w*\b.{0,30}\b(middle|cent(er|re)))\b", re.I)


def _meet(steps: list[dict], facts: list[str]) -> list[dict]:
    """A car from the left and a truck from the right that drive towards each other meet once. Without this, they drive past each other or stand in a row."""
    side: dict[str, str] = {}
    for step in steps:
        for n in step["new"]:
            if m := re.match(r"(left|right)\b(?: of (?:the )?(.+))?$", n["at"].lower().strip()):
                if not m[2] or any(k["name"].lower() == m[2] and scenery_for(k["draw"]) for s in steps for k in s["new"]):
                    side[n["name"].lower()] = m[1]
    movers = [name for name in side if any(h["does"] == "moves" and h["who"].lower() == name for s in steps for h in s["happens"])]
    when = next((i for i, s in enumerate(steps) if _MEET.search(s["say"]) and all(any(n["name"].lower() == m for t in steps[:i + 1] for n in t["new"]) for m in movers)), None)
    if when is None or len(movers) != 2 or [side[m] for m in movers] != ["left", "right"] or not any(re.search(r"\beach other\b|\bmeet", text, re.I) for text in (*facts, *(s["say"] for s in steps))):
        return steps
    result = []
    for i, step in enumerate(steps):
        acts = [h for h in step["happens"] if h["who"].lower() not in movers]
        if i == when:
            acts = [{"who": name, "does": "moves", "to": "middle", "with": ""} for name in movers] + acts
        elif i < when:
            acts += [{"who": n["name"], "does": "glows", "to": "", "with": ""} for n in step["new"] if n["name"].lower() in movers]
        result.append({**step, "new": [{**n, "at": side[n["name"].lower()]} if n["name"].lower() in movers else n for n in step["new"]], "happens": acts})
    return result


_SIDE_BY_SIDE = re.compile(r"\b(next to|beside|close to|near) (each other|one another)\b|\bside by side\b|\bstart (out )?together\b", re.I)


def _part(steps: list[dict]) -> list[dict]:
    """Two boats start next to each other and sail away. So they start together, and the one that goes to the left stands on the left. Otherwise they would have to pass each other."""
    for i, step in enumerate(steps):
        if len(step["new"]) < 2 or not _SIDE_BY_SIDE.search(step["say"]):
            continue
        goes = {h["who"].lower(): h["to"].lower().strip() for s in steps[i:] for h in reversed(s["happens"]) if h["does"] == "moves" and h["to"].lower().strip() in ("left", "right")}
        pair = [n for n in step["new"] if n["name"].lower() in goes]
        if len(pair) == 2 and {goes[n["name"].lower()] for n in pair} == {"left", "right"}:
            one, two = sorted(pair, key=lambda n: goes[n["name"].lower()])
            new = [n for n in step["new"] if n not in pair] + [{**one, "at": "middle"}, {**two, "at": f'right of {one["name"]}'}]
            return [*steps[:i], {**step, "new": new}, *steps[i + 1:]]
    return steps


def _to_what_is_said(steps: list[dict]) -> list[dict]:
    """Rabbits that "hop towards the carrot on the left" go to the carrot. With only "left", they would run past it."""
    place: dict[str, str] = {}
    result = []
    for step in steps:
        place.update({n["name"].lower(): n["at"].lower().strip() for n in step["new"]})

        def goal(h: dict) -> str:
            side = h["to"].lower().strip()
            if h["does"] == "moves" and side in ("left", "right") and not re.search(r"\b(past|away)\b", step["say"], re.I):
                for name, at in place.items():
                    if name != h["who"].lower() and re.match(rf"{side}\b(?! of)", at) and re.search(rf"\b(to|towards?|reach(es)?) (the |a |an |its |their |his |her )?(\w+ )?{re.escape(name)}\b", step["say"], re.I):
                        return name
            return h["to"]

        result.append({**step, "happens": [{**h, "to": goal(h)} for h in step["happens"]]})
    return result


def _touch(steps: list[dict]) -> list[dict]:
    """A finger that touches the stove goes there. It does not send dots."""
    def moves(h: dict, say: str) -> bool:
        return h["does"] == "flows" and bool(h["to"].strip()) and re.search(rf"\b{re.escape(h['who'])}s? (\w+ )?touch(es)?\b.*\b{re.escape(h['to'].strip())}\b", say, re.I) is not None

    return [{**s, "happens": [{**h, "does": "moves", "with": ""} if moves(h, s["say"]) else h for h in s["happens"]]} for s in steps]


def _said_colours(steps: list[dict]) -> list[dict]:
    """A boat with the words "Red boat" is red."""
    def coloured(n: dict) -> str:
        words, draw = (re.findall(r"[a-z]+", n[key].lower()) for key in ("words", "draw"))
        fits = len(words) > 1 and words[0] in COLOURS and set(words[1:]) & set(draw) and not set(draw) & set(COLOURS)
        return f'{words[0]} {n["draw"]}' if fits else n["draw"]

    return [{**s, "new": [{**n, "draw": coloured(n)} for n in s["new"]]} for s in steps]


def _no_backdrop(steps: list[dict]) -> list[dict]:
    """The stage has its own background. A blue sheet called "sky" would stand among the things."""
    gone = {n["name"].lower() for s in steps for n in s["new"] if re.search(r"\bback(ground|drop)\b", n["at"].lower()) and (scenery_for(n["draw"]) or is_shape(n["draw"]))}
    kept = [{**s, "new": [n for n in s["new"] if n["name"].lower() not in gone], "happens": [h for h in s["happens"] if h["who"].lower() not in gone]} for s in steps]
    return kept if any(s["new"] for s in kept) else steps


_FEELINGS = (("sad unhappy crying upset lonely", "crying face"), ("angry furious mad", "angry face"), ("scared afraid frightened", "fearful face"), ("surprised amazed", "astonished face"), ("tired sleepy", "yawning face"),
             ("sleeping asleep", "sleeping face"), ("sick ill", "face with thermometer"))


def _feeling(n: dict) -> str | None:
    """A sad boy must not smile. The people in the box of drawings all do, so he gets a face that feels something."""
    said = set(re.findall(r"[a-z]+", f'{n["name"]} {n["words"]} {n["draw"]}'.lower()))
    return next((face for words, face in _FEELINGS if said & set(words.split())), None) if drawing_for(n["draw"]) in _FACES else None


_DATE = re.compile(r"^((?:1\d|20|21)\d\d|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*)\b[:,\- ]*(.*)$", re.I)


_NO_EVENT = re.compile(r"(the |our |a )?((next|first|final|last|second|third|another) (event|year|date|step|stop|thing|moment)|event|year|timeline)\b", re.I)


def _event_in(say: str, when: str) -> str:
    """What a sentence says about a year: "In 1999, the house got a new roof." becomes "The house got a new roof"."""
    rest = " ".join(re.sub(rf"\b((in|by|since|around|from) )?{re.escape(when)}\b,?", " ", say, flags=re.I).strip(" .").split())
    return f"{rest[:1].upper()}{rest[1:]}"


def _named_events(steps: list[dict]) -> list[dict]:
    """An event of a timeline called "The next event is" gets what another sentence tells about that year."""
    better = {}
    for step in steps:
        for e in (step["chart"] or {}).get("events", []):
            if _NO_EVENT.match(e["what"].strip()):
                told = (_event_in(s["say"], e["when"]) for s in steps if re.search(rf"\b{re.escape(e['when'])}\b", s["say"]))
                if found := next((w for w in told if w and len(w) <= 40 and not _NO_EVENT.match(w)), None):
                    better[e["when"]] = found
    return [{**s, "chart": {**s["chart"], "events": [{**e, "what": better[e["when"]]} if e["when"] in better and _NO_EVENT.match(e["what"].strip()) else e for e in s["chart"]["events"]]}}
            if better and (s["chart"] or {}).get("kind") == "timeline" else s for s in steps]


def _with_charts(steps: list[dict], title: str) -> list[dict]:
    """The steps after loose things that are meant to be a chart have become one."""
    return _named_events(_compare_amounts(_real_bars(_timeline(_readable(steps), title))))


def _timeline(steps: list[dict], title: str = "") -> list[dict]:
    """Loose dots called "2019 Idea" and "2021 First shop" beside a line are meant to be a timeline, so it is drawn as one that grows."""
    if "timeline" not in title.lower() and not any("timeline" in f'{n["name"]} {n["draw"]}'.lower() for s in steps for n in s["new"]):
        return steps
    dated = [[(n["name"].lower(), m[1], m[2]) for n in s["new"] if (m := _DATE.match(n["words"].strip()))] for s in steps]
    if len({when for found in dated for _, when, _ in found}) < 2:
        return steps
    called = {name: when for found in dated for name, when, _ in found}
    what: dict[str, str] = {}
    told = set(called)  # things that belong to a year
    for step, found in zip(steps, dated):
        for _, when, words in found:
            what[when] = what.get(when) or words
        for n in step["new"]:  # a flag above 1990 with the word "opened" says what happened in 1990
            when = next((w for name, w in called.items() if re.search(rf"\b({re.escape(name)}|{re.escape(w)})\b", n["at"].lower())), None)
            if when and n["name"].lower() not in called:
                what[when] = what.get(when) or n["words"] or n["name"]
                told.add(n["name"].lower())
    for when in set(called.values()):
        for step in steps:
            if not what.get(when) and re.search(rf"\b{when}\b", step["say"]) and "timeline" not in step["say"].lower():
                what[when] = _event_in(step["say"], when)[:40]
    result, shown = [], []
    for step, found in zip(steps, dated):
        new = [when for _, when, _ in found if when not in shown]
        shown += new
        if new:
            step = {**step, "chart": {"kind": "timeline", "events": [{"when": w, "what": what.get(w, "")} for w in shown[-6:]]}, "new": [], "happens": []}
        else:
            step = {**step, "new": [n for n in step["new"] if n["name"].lower() not in told and not re.search(r"\b(time)?line\b", f'{n["name"]} {n["draw"]}'.lower())]}
        result.append(step)
    while not result[0]["new"] and not result[0]["chart"]:  # it only said that a timeline will come
        steps, result = steps[1:], result[1:]
    names = {n["name"].lower() for s, r in zip(steps, result) for n in s["new"] if n not in r["new"]}
    return [{**s, "happens": [h for h in s["happens"] if not {h["who"].lower(), h["to"].lower()} & names]} for s in result]


_LATEX = {r"\div": "÷", r"\times": "×", r"\cdot": "·", r"\approx": "≈", "$": "", r"\(": "", r"\)": ""}


def _readable(steps: list[dict]) -> list[dict]:
    """Labels for people: no LaTeX, no underscores. A calculation among the things becomes a real formula. "Person 1" is one person."""
    def words(text: str) -> str:
        for sign, plain in _LATEX.items():
            text = text.replace(sign, plain)
        return " ".join(text.replace("_", " ").split())

    def one(n: dict) -> dict:
        single = n["count"] == 1 and re.search(r"\b(person|man|woman|child)(\d|\b)", f'{n["name"]} {n["words"]}', re.I) and re.search(r"\b(people|persons|figures?|user|users)\b", n["draw"], re.I)
        return {**n, "name": "waves" if n["name"].lower() == "microwaves" and "wav" in n["draw"].lower().replace("microwave", "") else n["name"].replace("_", " "), "words": words(n["words"]), **({"draw": "person"} if single else {})}

    result, twins, waves = [], {}, False
    for step in steps:
        twice = {n["name"].lower() for n in step["new"] if sum(m["name"].lower() == n["name"].lower() for m in step["new"]) > 1 and n["words"].strip()}
        for name in twice:  # two things called "people" with the words "Person 1" and "Person 2"
            twins[name] = [n["words"].lower() for n in step["new"] if n["name"].lower() == name and n["words"].strip()]
        step = {**step, "new": [{**n, "name": n["words"].lower()} if n["name"].lower() in twice and n["words"].strip() else n for n in step["new"]],
                "happens": [{**h, "who": who} for h in step["happens"] for who in twins.get(h["who"].lower(), [h["who"]])]}
        step = {**step, "happens": [h for h in step["happens"] if h["does"] != "turns" or h["to"].lower().strip() not in _STATES]}  # a lever that turns down does not become something else
        step = {**step, "new": [one(n) for n in step["new"]], "happens": [{**h, "who": h["who"].replace("_", " "), "to": h["to"].replace("_", " ")} for h in step["happens"]]}
        waves |= any(n["name"] == "waves" for n in step["new"])
        if waves:  # the waves in an oven are not a second oven
            step = {**step, "happens": [{**h, **{k: "waves" for k in ("who", "to") if h[k].lower() == "microwaves"}} for h in step["happens"]]}
        silent = {n["name"].lower() for n in step["new"] if re.fullmatch(r"(large |big )?(text|words?|number|label)", n["draw"].lower().strip()) and not n["words"].strip()}  # a text without words
        if silent:
            step = {**step, "new": [n for n in step["new"] if n["name"].lower() not in silent], "happens": [h for h in step["happens"] if not {h["who"].lower(), h["to"].lower()} & silent]}
        sums = [n for n in step["new"] if _is_text(n) and "=" in n["words"] and re.search(r"\d", n["words"])]
        if sums and not step["chart"]:
            latex = sums[-1]["words"].replace("÷", r"\div ").replace("×", r"\times ")
            unit = re.sub(r"([A-Za-z][A-Za-z/ ]*)", lambda m: r"\text{ " + m[1].strip() + "}" if m[1].strip() not in ("div", "times") else m[1], latex)
            step = {**step, "chart": {"kind": "formula", "latex": unit}, "new": [], "happens": []}
        result.append(step)
    return result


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


def _same(one: dict, other: dict) -> bool:
    """The brain and then once more the brain is one brain, but a cup with "Hot" and a cup with "Cold" are two."""
    alike = one["draw"].lower() == other["draw"].lower() or drawing_for(one["draw"]) == drawing_for(other["draw"]) is not None
    return alike and one["count"] == other["count"] and (one["words"] == other["words"] or not one["words"] or not other["words"])


def cast(board: Storyboard, photos: dict[str, str] | None = None) -> Storyboard:
    """Planners sometimes let something act that never came on the stage. Then it comes on by itself, right before.
    The user's own pictures are always there, because people added them on purpose."""
    steps = [{**s, "happens": [h for h in s["happens"] if h["does"] != "lights"]} for s in board.steps]  # from an earlier time; it is worked out again below
    around = " ".join([board.title, *board.facts, *(s["say"] for s in steps)])
    steps = [{**s, "new": [n if n["draw"].lower() in (photos or {}) else {**n, "draw": meant(n["draw"], around)} for n in s["new"]]} for s in steps]
    steps = _with_charts(steps, board.title)
    steps = _points_on_paper(_orbits(_start_elsewhere(_come_from_afar(_wires(_really_hit(_as_said(_touch(_to_what_is_said(_meet(_part(_said_colours(_no_backdrop(steps))), board.facts))))))))))
    steps = _true_sizes(_likely_counts(_by_name(steps, photos or {}), " ".join(board.facts)))
    form, how = board.form, board.how
    board = Storyboard(board.title, _show_calculations(_keep_the_chart(_show_rows(_show_equal_parts(steps)))), board.facts, board.seconds)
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
        step = {**step, "happens": [{**h, "does": "moves", "with": ""} if h["does"] == "flows" and h["to"].strip() and h["with"].lower().strip() == h["who"].lower().strip() else h for h in step["happens"]]}  # a bee does not send bees, it flies
        spoken = {h["who"].lower(): h["with"].strip() for h in step["happens"] if _is_text({"draw": h["who"], "words": ""}) and h["who"].lower() not in there}  # "text" acts, but nobody wrote it
        if spoken := {who: words for who, words in spoken.items() if who not in {n["name"].lower() for n in step["new"]}}:
            step = {**step, "new": [*step["new"], *({"name": who, "draw": "text", "at": "middle", "size": "large", "words": words, "count": 1} for who, words in spoken.items() if words)],
                    "happens": [h for h in step["happens"] if h["who"].lower() not in spoken]}
        for n in step["new"]:
            name, number = n["name"].lower(), 2
            if name in there & before.keys() and name not in {m["name"] for m in new} and _same(before[name], n):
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
            asked = [h["who"], *([h["to"]] if h["does"] in ("flows", "points", "connects") and h["to"].strip() else [])]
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
    return Storyboard(board.title, _light_up(_never_still(_really_fall(_really_rise(steps)))), board.facts, board.seconds, form, how)


def labelled(board: Storyboard) -> Storyboard:
    """For learning, everything has its name below it. The scenery and what is written anyway need none."""
    seen: set[str] = set()

    def one(n: dict) -> dict:
        name = re.sub(r"[ _]*\d+$", "", n["name"]).replace("_", " ").strip()
        plain = not name or scenery_for(n["draw"]) or _is_text(n) or n["words"].strip() or name.lower() in seen or len(name) > 18
        seen.add(name.lower())
        return n if plain else {**n, "words": name[:1].upper() + name[1:]}
    return replace(board, steps=[{**s, "new": [one(n) for n in s["new"]]} for s in board.steps])


def reworded(board: dict, words: dict[str, str]) -> dict:
    """The plan after the user has changed words in the video, so that a later change starts from them."""
    def new(value):
        if isinstance(value, dict):
            return {k: new(v) if k not in ("name", "who", "draw", "at") else v for k, v in value.items()}
        return [new(v) for v in value] if isinstance(value, list) else words.get(value, value) if isinstance(value, str) else value
    return new(board)


def wishes(board: Storyboard, is_known: Callable[[str], bool]) -> list[str]:
    """What an artist has to draw, because there is no ready drawing for it."""
    asked = [n["draw"] for s in board.steps for n in s["new"] if not _is_text(n)] + [h["to"] for s in board.steps for h in s["happens"] if h["does"] == "turns" and h["to"].lower().strip() not in COLOURS]
    return [w for w in dict.fromkeys(asked) if w.strip() and not is_known(w)]


class NoDrawing(ValueError):
    """The answer is not a drawing."""


_IN_WORDS = {w: str(i) for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve".split())}
_QUOTED = re.compile(r"[\"“”]([^\"“”]{3,40})[\"“”]|\bwords? ([A-Z][\w' ]{2,40}?)(?=[.!?,]|$)")


_SHARES = (re.compile(rf"({_NUMBER}) ?(?:%|percent)(?: (?:for|of|on|is|are))? ([A-Za-z][A-Za-z ]{{1,20}}?)(?=\s*(?:,|\.|;|$| and ))", re.I),
           re.compile(rf"([A-Za-z][A-Za-z ]{{1,20}}?):? ({_NUMBER}) ?(?:%|percent)", re.I))


def asked_pie(prompt: str, board: Storyboard) -> Storyboard:
    """Somebody asked for a pie chart and gave its numbers, but the plan has none, or a pie to eat. Then the program makes it from the request."""
    if not re.search(r"\bpie (chart|graph)\b", prompt, re.I) or any(s["chart"] and s["chart"]["kind"] == "pie" for s in board.steps):
        return board
    told = prompt.split(":", 1)[-1]
    parts = [(name.strip(), float(n)) for n, name in _SHARES[0].findall(told)] or [(name.strip(), float(n)) for name, n in _SHARES[1].findall(told)]
    names = [name[:1].upper() + name[1:] for name, _ in parts]
    if not 2 <= len(parts) <= 8 or len(set(names)) < len(names) or not 99 <= sum(v for _, v in parts) <= 101:
        return board
    values = [int(v) if v == int(v) else v for _, v in parts]
    first, last = names[values.index(max(values))], names[values.index(min(values))]
    says = ["Each slice shows a share of the whole.", *([f"{first} is the largest part, with {max(values)} percent.", f"{last} is the smallest part, with {min(values)} percent."] if values.count(max(values)) == values.count(min(values)) == 1 else [])]
    return Storyboard(board.title, [{"new": [], "chart": {"kind": "pie", "labels": names, "values": values} if i == 0 else None, "say": say, "happens": []} for i, say in enumerate(says)], board.facts, board.seconds)


def faults(prompt: str, board: Storyboard, is_known: Callable[[str], bool]) -> list[str]:
    """What is certainly weak in a plan, found without any AI. In our blind test, the AI called 12 of 19 bad videos good. But none of the 9 good ones
    lacked a drawing, and 10 of the bad ones did. So the program chooses between plans, and not the AI."""
    steps, found = board.steps, [f"no drawing for {w}" for w in wishes(board, is_known)]
    shown = " ".join([*(f'{n["draw"]} {n["words"]} {n["name"]} {n["count"]}' for s in steps for n in s["new"]), *(f'{h["with"]} {h["to"]}' for s in steps for h in s["happens"]), *(str(s["chart"]) for s in steps if s["chart"])]).lower()
    said = f'{shown} {" ".join(s["say"] for s in steps)}'.lower()
    numbers = {_IN_WORDS.get(w, w) for w in re.findall(r"\d+(?:\.\d+)?|[a-z]+", said)}
    copies = {str(n) for s in steps for n in {sum(re.sub(r"[ 0-9]+$", "", o["name"]) == re.sub(r"[ 0-9]+$", "", n["name"]) for o in s["new"]) for n in s["new"]}}  # three balloons one by one
    found += [f"the number {n} is missing" for n in dict.fromkeys(re.findall(r"(?<![\w:.])\d+(?:\.\d+)?(?!:)\b", prompt)) if n not in numbers | copies and not re.search(rf"\b{n}[- ]year", prompt)]
    looks = " ".join(filter(None, [shown, *(find(n["draw"]) or "" for s in steps for n in s["new"])]))
    found += [f"nothing is {c}" for c in dict.fromkeys(re.findall(r"[a-z]+", prompt.lower())) if c in COLOURS and not re.search(rf"\b{c}", looks)]
    found += [f'the words "{words}" are missing' for m in _QUOTED.finditer(prompt) if (words := (m[1] or m[2]).strip()) and words.lower() not in said]
    if not any(s["chart"] for s in steps) and len({n["name"] for s in steps for n in s["new"]}) < 2:
        found.append("there is only one thing to see")
    if not any(s["chart"] for s in steps) and not any(h["does"] in ("moves", "flows", "turns", "grows", "shrinks", "leaves", "connects", "points", "spins") for s in steps for h in s["happens"]):
        found.append("nothing moves")
    kinds = {s["chart"]["kind"] for s in _with_charts(steps, board.title) if s["chart"]}
    found += [f"there is no {name}" for name, words, kind in (("timeline", r"time ?line", "timeline"), ("bar chart", r"bar (chart|graph)", "bars"), ("pie chart", r"pie (chart|graph)", "pie")) if re.search(rf"\b{words}\b", prompt, re.I) and kind not in kinds]
    return found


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
