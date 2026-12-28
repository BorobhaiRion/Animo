"""Ready-made moving parts for "how" and "why" questions. The program sees that a question may fit, and the AI fills in a short form or says that it does not.

When the parts were only offered as one more chart, the AI never chose one in ten questions made for them.
"""

from __future__ import annotations

import json
import re

from .llm import ROOT
from .planner import Storyboard, _list, _object, _stems, _text
from .process import Cancel

_FOLDER = ROOT / "prompts/parts"
EXAMPLES = json.loads((_FOLDER / "examples.json").read_text("utf-8"))
START = [{"role": "system", "content": (_FOLDER / "system.md").read_text("utf-8").strip()}, *(m for e in EXAMPLES for m in (
    {"role": "user", "content": e["question"]}, {"role": "assistant", "content": json.dumps(e["answer"], ensure_ascii=False)}))]
_LIKE = _stems(" ".join(e["like"] for e in EXAMPLES))
_ASKS = re.compile(r"^\W*(how|why|what (happens|makes|keeps|causes)|explain (how|why))\b", re.I)
_FACTS = _list(_text(170, 3), 1, 3)
_PUSH = {"enum": ["few", "some", "many"]}
_SIDE = _object(name=_text(22, 1), draw=_text(30, 2), particles=_list(_PUSH, 3, 4))
FORM = {"anyOf": [
    _object(facts=_FACTS, part={"const": "none"}),
    _object(facts=_FACTS, part={"const": "pressure"}, title=_text(50, 3), left=_SIDE, right=_SIDE, wall=_text(22, 1),
            steps=_list(_object(open={"type": "boolean"}, say=_text(120, 4)), 3, 4)),
    _object(facts=_FACTS, part={"const": "loop"}, title=_text(50, 3), intro=_text(120, 4),
            places=_list(_object(name=_text(18, 1), draw=_text(30, 2), does=_text(120, 4), sends=_text(24, 2)), 2, 4)),
]}


def may_fit(prompt: str) -> bool:
    return bool(_ASKS.match(prompt)) and bool(_stems(prompt) & _LIKE)


def plan(model, prompt: str, seed: int = 0, cancel: Cancel | None = None) -> Storyboard | None:
    """A plan with a moving part, or None if none of them shows the answer."""
    reply = model.chat([*START, {"role": "user", "content": prompt}], seed=seed, temperature=0.2, max_tokens=700, schema=FORM, cancel=cancel)
    try:
        form = json.loads(reply.text)
    except json.JSONDecodeError:
        return None
    return _pressure(form) if form["part"] == "pressure" else _loop(form) if form["part"] == "loop" else None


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
