"""What the app learns from "Good" and "Not good" under a video. The AI itself does not change, only what the program does and what it tells the AI.

- A picture that was wrong once is not drawn for that word again. This is a fixed rule, so it works from the first click.
- A plan that somebody liked becomes an example for similar ideas. Small models learn more from a good example than from any rule.

A regression that guesses which plan people will like was tried on 52 judged plans. It was right as often as a coin, so it is not here.
Everything stays in one file on this PC, and the user can delete it.
"""

from __future__ import annotations

import json
import threading
from dataclasses import replace
from pathlib import Path

from clawkit_words import drawing_for

from .planner import DOES, Storyboard, _short, _stems

MOST = 200  # the oldest ones are forgotten first
NOTHING, REFUSED = "-", " (not this)"  # the name stands there instead of a drawing: in a chart, and on the stage
REASONS = {"facts": "something in it was not true", "unclear": "it was hard to follow", "dull": "it was boring to look at", "other": "it did not show what was asked for"}


def _things(chart: dict):
    """Every named thing in a chart, as (name, wish, how to change the wish)."""
    for key, value in chart.items():
        if isinstance(value, dict):
            yield from _things(value)
        elif isinstance(value, list) and value and key != "beats" and all(isinstance(v, dict) for v in value):
            for v in value:
                yield from _things(v)
        elif key == "cast":  # of a cartoon: name, drawing and size
            for i, one in enumerate(value):
                yield one[0], one[1], lambda wish, value=value, i=i: value.__setitem__(i, [value[i][0], wish, *value[i][2:]])
        elif key == "draws":
            for i, name in enumerate(chart.get("names", [])[:len(value)]):
                yield name, value[i], lambda wish, value=value, i=i: value.__setitem__(i, wish)
        elif key == "draw" or key.endswith("_draw"):
            yield chart.get("name" if key == "draw" else key[:-5], ""), value, lambda wish, chart=chart, key=key: chart.__setitem__(key, wish)


def _drawn(wish: str, name: str) -> str | None:
    """The drawing that people really see. In a chart, the name is tried if there is no drawing for the wish."""
    return None if wish == NOTHING else drawing_for(wish) or drawing_for(name)


def pictures(board: dict | None) -> list[str]:
    """The names of everything in the video that has a drawing, so people can say which one was wrong."""
    found = []
    for step in (board or {}).get("steps", []):
        found += [n["name"] for n in step["new"] if not n["draw"].endswith(REFUSED) and drawing_for(n["draw"])]
        found += [name for name, wish, _ in _things(step["chart"] or {}) if name and _drawn(wish, name)]
    return list(dict.fromkeys(found))


def without(board: Storyboard, wrong: list[tuple[str, str]]) -> tuple[Storyboard, set[str]]:
    """The plan without pictures that were wrong before, and the wishes that become a card with their name."""
    said = [(_stems(name) or {name}, drawing) for name, drawing in wrong]

    def bad(name: str, drawing: str | None) -> bool:
        words = _stems(name) or {name.lower()}
        return any(drawing == d and (words <= w or w <= words) for w, d in said)

    steps, cards = json.loads(json.dumps(board.steps)), set()
    for step in steps:
        for n in step["new"]:
            if not n["draw"].endswith(REFUSED) and bad(n["name"], drawing_for(n["draw"])):
                n["draw"] += REFUSED
            if n["draw"].endswith(REFUSED):
                cards.add(n["draw"])
        for name, wish, put in _things(step["chart"] or {}):
            if bad(name, _drawn(wish, name)):
                put(NOTHING)
    return replace(board, steps=steps), cards


class Lessons:
    def __init__(self, file: Path):
        self._file, self._lock = file, threading.RLock()

    def _all(self) -> dict[str, dict]:
        try:
            return json.loads(self._file.read_text("utf-8"))
        except (OSError, ValueError):  # nothing learned yet, or the file is damaged
            return {}

    def put(self, key: str, lesson: dict | None) -> None:
        """One lesson for each video. A new opinion takes the place of the old one."""
        with self._lock:
            lessons = {k: v for k, v in self._all().items() if k != key} | ({key: lesson} if lesson else {})
            draft = self._file.with_suffix(".new")
            draft.write_text(json.dumps(dict(list(lessons.items())[-MOST:]), ensure_ascii=False, indent=1), "utf-8")
            draft.replace(self._file)

    def forget(self) -> None:
        with self._lock:
            self._file.unlink(missing_ok=True)

    def count(self) -> dict[str, int]:
        lessons = self._all().values()
        return {"liked": sum(bool(x.get("answer") or x.get("form") or x.get("story") or x.get("world")) for x in lessons), "wrong": len(self.wrong())}

    def wrong(self) -> list[tuple[str, str]]:
        return list(dict.fromkeys((name, drawing) for x in self._all().values() for name, drawing in x.get("wrong", [])))

    def example(self, prompt: str, form: bool, story: bool = False) -> list[dict]:
        """The liked plan for the most similar idea, if one is really similar. Otherwise the examples that came with the app are better."""
        said, kind = _stems(prompt), "story" if story else "form" if form else "answer"
        rated = [(len(said & (about := _stems(x["question"]))) / max(1, min(len(said), len(about))), len(said & about), i, x) for i, x in enumerate(self._all().values()) if x.get(kind)]
        best = max(rated, default=None, key=lambda r: r[:3])
        return [{"question": best[3]["question"], "answer": best[3][kind]}] if best and best[0] >= 0.5 and best[1] >= 2 else []


def lesson(prompt: str, board: dict | None, good: bool, wrong: list[str]) -> dict | None:
    """What one opinion teaches. None if it teaches nothing that helps with other ideas."""
    if not board:
        return None
    if not good:
        named, pairs = {w.lower() for w in wrong}, []
        for step in board["steps"]:
            pairs += [(n["name"], drawing_for(n["draw"])) for n in step["new"] if n["name"].lower() in named]
            pairs += [(name, _drawn(wish, name)) for name, wish, _ in _things(step["chart"] or {}) if name.lower() in named]
        pairs = [p for p in dict.fromkeys(pairs) if p[1]]
        return {"question": prompt, "wrong": pairs} if pairs else None
    if board.get("form"):
        kind = {"story": "story", "world": "world"}.get(board["form"].get("part"), "form")  # a cartoon is an example for cartoons only
        return {"question": prompt, kind: {k: v for k, v in board["form"].items() if k != "part" or kind == "form"}}
    if any((s["chart"] or {}).get("kind") == "show" for s in board["steps"]):  # the planner does not know these
        return None
    steps = [_short({**s, "happens": [h for h in s["happens"] if h["does"] in DOES]}) for s in board["steps"]]
    return {"question": prompt, "answer": {"facts": board["facts"], "picture": " ".join(s["say"] for s in board["steps"])[:220], "title": board["title"], "steps": steps}}


def told(prompt: str, feedback: dict | None) -> str:
    """The idea together with what the user did not like about the last video."""
    if not feedback or feedback["good"]:
        return prompt
    why = [REASONS[r] for r in feedback["reasons"]] + ([feedback["text"]] if feedback["text"] else [])
    return prompt if not why else f"{prompt}\nThe user has seen a video about it and did not like it: {'; '.join(why)}. Explain it in another and better way."
