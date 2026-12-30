"""Ready-made ways to explain, for "how" and "why" questions. A strong model thought them up ahead of time: what kinds of explanations there are, how each
one looks, and good examples. The AI on this PC only chooses one and fills in a short form, or says that none fits.

When two of them were only offered as one more chart, the AI never chose one in ten questions made for them.
"""

from __future__ import annotations

import json
import re

from clawkit_words import is_known, meant

from .llm import ROOT
from .planner import Storyboard, _list, _object, _stems, _text, with_word
from .process import Cancel

_FOLDER = ROOT / "prompts/parts"
EXAMPLES = json.loads((_FOLDER / "examples.json").read_text("utf-8"))  # one for each way, always told
LIBRARY = json.loads((_FOLDER / "library.json").read_text("utf-8"))  # more of them. The closest two are told as well


def _told(examples: list[dict]) -> list[dict]:
    return [m for e in examples for m in ({"role": "user", "content": e["question"]}, {"role": "assistant", "content": json.dumps(e["answer"], ensure_ascii=False)})]


START = [{"role": "system", "content": (_FOLDER / "system.md").read_text("utf-8").strip()}, *_told(EXAMPLES)]
_ASKS = re.compile(r"^\W*(how|why|what (happens|makes|keeps|causes)|explain (how|why))\b", re.I)
_COUNTS = re.compile(r"\bhow (many|much|old|tall|far|long|often|big|fast|do i spend)\b|\d", re.I)  # these want a number or a chart
_SAY = _text(120, 4)
_FIRST = {"facts": _list(_text(170, 3), 1, 3), "see": _text(120, 3)}
_AMOUNT, _PUSH = {"enum": ["none", "few", "some", "many"]}, {"enum": ["few", "some", "many"]}
_THING, _YES = _object(name=_text(20, 1), draw=_text(30, 2)), {"type": "boolean"}
_SIDE = _object(name=_text(22, 1), draw=_text(30, 2), particles=_list(_PUSH, 3, 4))


def _form(part: str, **fields) -> dict:
    return _object(**_FIRST, part={"const": part}, title=_text(50, 3), **fields, scientific_word=_text(24))  # the word comes last. When it was asked for first, the AI no longer found the right picture for a floating boat


FORM = {"anyOf": [
    _form("zoom", name=_text(20, 1), draw=_text(30, 2), inside=_text(26, 2), color=_text(10), other=_text(20), other_color=_text(10),
          moments=_list(_object(does={"enum": ["in rows", "still", "shake", "around", "apart", "together", "mix"]}, say=_SAY), 2, 4)),
    _form("way", moves=_YES, places=_list(_object(name=_text(18, 1), draw=_text(30, 2), say=_SAY, sends=_text(20)), 3, 5)),
    _form("mix", things=_list(_object(name=_text(18, 1), draw=_text(30, 2), say=_SAY), 2, 3), needs=_text(16), result=_THING, says=_list(_SAY, 1, 2)),
    _form("barrier", source=_THING, target=_THING, wall=_THING, what=_text(20, 2), moments=_list(_object(wall=_YES, through=_AMOUNT, say=_SAY), 2, 4)),
    _form("forces", name=_text(18, 1), draw=_text(30, 2), pushes=_list(_object(name=_text(24, 2), toward={"enum": ["up", "down", "left", "right"]}, strength=_list(_AMOUNT, 2, 4)), 2, 2),
          water=_YES, says=_list(_SAY, 2, 4)),
    _form("race", fast=_THING, slow=_THING, start=_THING, goal=_THING, says=_list(_SAY, 3, 4)),
    _form("pressure", left=_SIDE, right=_SIDE, wall=_text(22, 1), steps=_list(_object(open=_YES, say=_SAY), 3, 4)),
    _form("loop", intro=_SAY, places=_list(_object(name=_text(18, 1), draw=_text(30, 2), does=_SAY, sends=_text(24, 2)), 2, 4)),
    _object(**_FIRST, part={"const": "none"}),
]}


def may_fit(prompt: str) -> bool:
    return bool(_ASKS.match(prompt)) and not _COUNTS.search(prompt)


def _closest(prompt: str, most: int = 2) -> list[dict]:
    said = _stems(prompt)
    rated = sorted(((len(said & _stems(f'{e["question"]} {e["answer"]["title"]}')), -i) for i, e in enumerate(LIBRARY)), reverse=True)
    return [LIBRARY[-i] for mark, i in rated[:most] if mark]


def plan(model, prompt: str, seed: int = 0, cancel: Cancel | None = None, extra: str = "", liked: list[dict] | None = None) -> Storyboard | None:
    """A plan with a ready-made way to explain, or None if none of them shows the answer."""
    reply = model.chat([*START, *_told([*(liked or []), *_closest(prompt)][:2][::-1]), {"role": "user", "content": prompt + extra}], seed=seed, temperature=0.2, max_tokens=900, schema=FORM, cancel=cancel)
    try:
        board = build(json.loads(reply.text))
    except (json.JSONDecodeError, KeyError):
        return None
    if board:
        board.seconds = round(reply.seconds, 1)
    return board


def build(form: dict) -> Storyboard | None:
    """The plan for a filled-in form. None if it would show nothing."""
    if form["part"] == "world":
        from . import worldplan

        return worldplan.build(form)
    form = _sorted_out(form)
    board = {"pressure": _pressure, "loop": _loop, "none": lambda form: None}.get(form["part"], _show)(form)
    return board and Storyboard(with_word(board.title, form.get("scientific_word", "")), board.steps, board.facts, 0, form)


def only(part: str) -> dict:
    """The form of one way to explain, for somebody who changes it."""
    return next(f for f in FORM["anyOf"] if f["properties"]["part"]["const"] == part)


def _sorted_out(form: dict) -> dict:
    """The form with the right drawing for words with two meanings, and without drawings that do not exist. Then a name stands on the plate, which is better than a wrong picture."""
    around = " ".join(_texts(form))

    def clean(x):
        if isinstance(x, list):
            return [clean(y) for y in x]
        if not isinstance(x, dict):
            return x
        return {k: (wish if is_known(wish := meant(v, around)) else "") if k == "draw" else clean(v) for k, v in x.items()}
    return clean(form)


def _texts(x) -> list[str]:
    return [t for y in (x.values() if isinstance(x, dict) else x) for t in ([y] if isinstance(y, str) else _texts(y) if isinstance(y, (dict, list)) else [])]


_POINTS = [{"role": "system", "content": (_FOLDER / "points.md").read_text("utf-8").strip()}, *_told(json.loads((_FOLDER / "points.json").read_text("utf-8")))]


def from_points(model, title: str, points: list[str], seed: int = 0, cancel: Cancel | None = None, causes: bool = False, seen: dict[str, str] | None = None) -> Storyboard | None:
    """The key sentences of a text, each with one clear picture. The AI shortens them and says what to draw, and a sentence with another number stays as it was written.
    With ``causes``, one thing leads to the next, and arrows show that. ``seen`` are pictures that people know already: name and drawing."""
    from .data import same_numbers

    count = len(points)
    schema = _object(title=_text(50, 3), places=_list(_object(say=_text(130, 4), name=_text(18, 1), draw=_text(30, 2)), count, count))
    model.use(_POINTS)
    reply = model.chat([*_POINTS, {"role": "user", "content": f"{title}\n" + "\n".join(f"{i}. {p}" for i, p in enumerate(points, 1)) + (f"\nPeople know these pictures already. Use them wherever they fit: {', '.join(seen.values())}." if seen else "")}], seed=seed, temperature=0.2, max_tokens=700, schema=schema, cancel=cancel)
    try:
        form = _sorted_out(json.loads(reply.text))
    except json.JSONDecodeError:
        return None
    says = [p["say"] if same_numbers(p["say"], whole) or set(re.findall(r"\d+", p["say"])) <= set(re.findall(r"\d+", whole)) else whole for p, whole in zip(form["places"], points)]
    given = {"names": [p["name"] for p in form["places"]], "draws": [p["draw"] for p in form["places"]], "travels": False, "link": causes}
    return Storyboard(form["title"], [_step(say, {"kind": "show", "part": "way", "with": given} if i == 0 else None) for i, say in enumerate(says)], points, round(reply.seconds, 1))


def _show(form: dict) -> Storyboard | None:
    """The six ways of ``clawkit/explain.py``. A form that would show nothing is no use."""
    part, twice = form["part"], lambda things: len({t["name"].lower() for t in things}) < len(things)
    if part == "way":
        places = form["places"]
        if twice(places):
            return None
        says = [p["say"] for p in places]
        given = {"names": [p["name"] for p in places], "draws": [p["draw"] for p in places], "carries": [p["sends"] if form["moves"] else "" for p in places[:-1]], "travels": form["moves"]}
    elif part == "mix":
        if twice([*form["things"], form["result"]]):
            return None
        says = [*(t["say"] for t in form["things"]), *form["says"]]
        given = {"names": [t["name"] for t in form["things"]], "draws": [t["draw"] for t in form["things"]], "result": form["result"]["name"], "result_draw": form["result"]["draw"], "what": form["needs"]}
    elif part == "barrier":
        moments = form["moments"]
        if not any(m["wall"] for m in moments):
            return None
        for m in moments:  # without a wall, nothing is held back
            m["through"] = m["through"] if m["wall"] else "many"
        says = [m["say"] for m in moments]
        given = {**{f"{key}{end}": value for key in ("source", "target", "wall") for end, value in (("", form[key]["name"]), ("_draw", form[key]["draw"]))}, "what": form["what"],
                 "steps": [(m["wall"], m["through"]) for m in moments]}
    elif part == "forces":
        says, sideways = form["says"], form["pushes"][0]["toward"] in ("left", "right")
        first = next((p for p in form["pushes"] if p["toward"] in ("up", "right")), None)
        against = next((p for p in form["pushes"] if p["toward"] == ("left" if sideways else "down")), None)
        if first is None or against is None or (first["toward"] == "right") != sideways:  # they do not push against each other
            return None
        strength = [tuple(p["strength"][min(i, len(p["strength"]) - 1)] for p in (first, against)) for i in range(len(says))]
        if len(set(strength)) < 2:
            return None
        given = {"name": form["name"], "draw": form["draw"], "one": first["name"], "other": against["name"], "steps": strength, "around": "water" if form["water"] else "", "sideways": sideways}
    elif part == "race":
        says = form["says"]
        given = {f"{key}{end}": value for key, field in (("one", "fast"), ("other", "slow"), ("start", "start"), ("goal", "goal")) for end, value in (("", form[field]["name"]), ("_draw", form[field]["draw"]))}
    else:
        moments = form["moments"]
        if len({m["does"] for m in moments}) < 2:
            return None
        says = [m["say"] for m in moments]
        given = {**{key: form[key] for key in ("name", "inside", "color", "other", "other_color")}, "draw": form["draw"], "steps": [m["does"] for m in moments]}
    return Storyboard(form["title"], [_step(say, {"kind": "show", "part": part, "with": given} if i == 0 else None) for i, say in enumerate(says)], form["facts"])


def _step(say: str, chart: dict | None = None) -> dict:
    return {"new": [], "chart": chart, "say": say, "happens": []}


def _one_way(amounts: list[str]) -> list[str]:
    """Air that is pumped in does not get less first. If the amount goes down and then up, or the other way round, the end counts."""
    level = [("few", "some", "many").index(a) for a in amounts]
    moves = [b - a for a, b in zip(level, level[1:]) if b != a]
    return amounts if not moves or min(moves) > 0 or max(moves) < 0 else [amounts[0], *[amounts[-1]] * (len(amounts) - 1)]


def _pressure(form: dict) -> Storyboard | None:
    a, b = (_one_way(form[side]["particles"]) for side in ("left", "right"))
    seen = [(a[min(i, len(a) - 1)], b[min(i, len(b) - 1)], s["open"]) for i, s in enumerate(form["steps"])]
    if not any(a != b for a, b, is_open in seen if not is_open) or len(set(seen)) < 2:  # nothing pushes harder, so it explains nothing
        return None
    sides = {side: {key: form[side][key] for key in ("name", "draw")} for side in ("left", "right")}
    steps, before = [], None
    for s, now in zip(form["steps"], seen):
        chart = {"kind": "pressure", "left": {**sides["left"], "push": now[0]}, "right": {**sides["right"], "push": now[1]}, "wall": form["wall"], "open": now[2]}
        steps.append(_step(s["say"], chart if now != before else None))
        before = now
    return Storyboard(form["title"], steps, form["facts"])


def _loop(form: dict) -> Storyboard | None:
    names = [p["name"].lower() for p in form["places"]]
    if len(set(names)) < len(names):
        return None
    chart = {"kind": "loop", "places": [{key: p[key] for key in ("name", "draw", "sends")} for p in form["places"]]}
    says = [p["does"] if p["name"].lower() in p["does"].lower() else f'{p["name"]}: {p["does"][:1].lower()}{p["does"][1:]}' for p in form["places"]]
    return Storyboard(form["title"], [_step(form["intro"], chart), *map(_step, says)], form["facts"])
