"""The scene in modules. One model writes the scene in plain words, divided into modules. Another one builds each module from
these words, while it knows what is already on the stage. A program checks every module at once, so a mistake is corrected
where it was made and not in the finished video.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import dataclass, field

from . import planner
from .llm import ROOT
from .planner import STEP, Storyboard, _complete, _list, _object, _stems, _text
from .process import Cancel
from .reader import Brief

_MODULE = _object(shows=_text(330, 15), say=_text(120, 4))
_SCENE = _object(facts=_list(_text(170, 3), 1, 4), picture=_text(260, 20), title=_text(50, 3), modules=_list(_MODULE, 3, 6))
_SIDES = {"left", "right", "up", "down", "top", "bottom", "middle", "center", "centre", "away", "outside", "around", "itself"}


@dataclass
class Scene:
    """The scene that fits the brief best, in words."""
    title: str
    picture: str
    modules: list[dict]
    facts: list[str] = field(default_factory=list)

    def lines(self) -> list[str]:
        return [m["say"] for m in self.modules]


# -- examples: the same good plans that the planner knows, once in words and once as stage actions -------------------------

_DOES = {"flows": "{with} flow from {who} to {to}", "moves": "{who} moves to {to}", "points": "an arrow goes from {who} to {to}", "turns": "{who} turns into {to}", "spins": "{who} spins around itself",
         "connects": "lines connect all {who}", "grows": "{who} grows", "shrinks": "{who} shrinks", "glows": "{who} lights up", "shakes": "{who} shakes", "leaves": "{who} leaves"}


def _spoken(latex: str) -> str:
    """A formula as people type it: 20% = 20/100."""
    plain = re.sub(r"\\frac\{([^{}]*)\}\{([^{}]*)\}", r"\1/\2", latex)
    for code, sign in ((r"\times", "×"), (r"\div", "÷"), (r"\%", "%"), (r"\cdot", "×")):
        plain = plain.replace(code, sign)
    return " ".join(re.sub(r"\\text|[{}]", "", plain).split())


def in_words(step: dict) -> str:
    """A step as somebody would describe it."""
    step, said = _complete(step), []
    for n in step["new"]:
        many = f"{n['count']} " if n["count"] > 1 else "a "
        said.append(f"New: {many}{n['size']} {n['draw']} ({n['name']}), {n['at']}" + (f', with the words "{n["words"]}"' if n["words"] else ""))
    if (chart := step["chart"]) and chart["kind"] == "loop":
        said.append("A round trip: " + ", then ".join(f"{p['name']} sends {p['sends']}" for p in chart["places"]))
    elif chart and chart["kind"] == "show":
        said.append(f"A moving picture of the kind {chart['part']}")
    elif chart and chart["kind"] == "pressure":
        said.append(f"Two sides push on {chart['wall']}: {chart['left']['push']} particles in {chart['left']['name']}, {chart['right']['push']} in {chart['right']['name']}" + (", and the wall is open" if chart["open"] else ""))
    elif chart and chart["kind"] in ("trend", "groups"):
        said.append(f"A {'line through time' if chart['kind'] == 'trend' else 'chart with bars side by side'} for {', '.join(chart['labels'])}: " + "; ".join(f"{s['name']} {', '.join(map(str, s['values']))}" for s in chart["series"]))
    elif chart and chart["kind"] == "table":
        said.append(f"A table with {', '.join(chart['headers'])}: " + "; ".join(", ".join(r) for r in chart["rows"]))
    elif chart:
        said.append(f"A formula: {_spoken(chart['latex'])}" if chart["kind"] == "formula" else "A timeline with " + ", ".join(f"{e['when']} {e['what']}" for e in chart["events"]) if chart["kind"] == "timeline"
                    else f"A grid with {chart['rows']} rows and {chart['columns']} columns" if chart["kind"] == "grid" else f"A {chart['kind']} chart with " + ", ".join(f"{a} {b}" for a, b in zip(chart.get("labels", []), chart.get("values", []))))
    for h in step["happens"]:
        words = _DOES[h["does"]].format(**{**h, "with": h["with"] or "dots"})
        said.append(words[:1].upper() + words[1:])
    return ". ".join(said or ["The chart stays as it is"]) + "."


def _example_scene(entry: dict) -> list[dict]:
    a = entry["answer"]
    scene = {"facts": a["facts"], "picture": a["picture"], "title": a["title"], "modules": [{"shows": in_words(s), "say": s["say"]} for s in a["steps"]]}
    return [{"role": "user", "content": entry["question"]}, {"role": "assistant", "content": json.dumps(scene, ensure_ascii=False)}]


def _example_build(entry: dict) -> list[dict]:
    a, there, messages = entry["answer"], {}, []
    for number, step in enumerate(a["steps"], 1):
        messages += [{"role": "user", "content": _task(a["title"], a["picture"], number, len(a["steps"]), there, {"shows": in_words(step), "say": step["say"]})},
                     {"role": "assistant", "content": json.dumps(step, ensure_ascii=False)}]
        _after(there, _complete(step))
    return messages


def _task(title: str, picture: str, number: int, all_: int, there: dict[str, str], module: dict) -> str:
    head = f"New video: {title}. The scene: {picture}\n\n" if number == 1 else ""
    stage = ", ".join(f"{name} ({draw})" for name, draw in there.items()) or "nothing yet"
    return f'{head}Part {number} of {all_}. On the stage: {stage}.\nShow: {module["shows"]}\nCaption: {module["say"]}'


CHART = "the chart"  # it stays until something new comes


def _after(there: dict[str, str], step: dict) -> None:
    """Who is on the stage after a step."""
    if step["chart"]:
        there.clear()
        there[CHART] = step["chart"]["kind"]
    elif step["new"]:
        there.pop(CHART, None)
    for h in step["happens"]:
        if h["does"] == "leaves":
            there.pop(h["who"].lower(), None)
        elif h["does"] == "turns" and h["who"].lower() in there and h["to"]:
            there[h["who"].lower()] = h["to"]
    for n in step["new"]:
        there[n["name"].lower()] = n["draw"]


def _system(name: str) -> dict:
    return {"role": "system", "content": (ROOT / "prompts" / name / "system.md").read_text("utf-8").strip()}


_LIBRARY = planner.LIBRARY
PLAN_START = [_system("scenes"), *(m for e in (_LIBRARY[2], _LIBRARY[8]) for m in _example_scene(e))]
BUILD_START = [_system("builder"), *(m for e in (planner.EXAMPLES[1], _LIBRARY[8], _LIBRARY[0]) for m in _example_build(e))]


# -- the scene planner ---------------------------------------------------------------------------------------------------

def as_words(brief: Brief, shape: str, seconds: int) -> str:
    """The brief as the planner gets it."""
    lines = [brief.wants, f"({shape} video, about {seconds} seconds)"]
    if brief.must_show:
        lines.append("Must be shown: " + "; ".join(brief.must_show))
    if brief.avoid:
        lines.append("Avoid: " + "; ".join(brief.avoid))
    if brief.for_whom != "everybody":
        lines.append("For children: easy words, friendly things." if brief.for_whom == "children" else "For experts.")
    return "\n".join(lines)


def forgotten(brief: Brief, text: str) -> list[str]:
    """What the brief asks for and the plan does not have. Numbers have to be there exactly, words roughly."""
    said, digits = _stems(text), set(re.findall(r"\d+(?:[.,]\d+)?", text))
    lost, only_words = [], []
    for item in brief.must_show:
        numbers = set(re.findall(r"\d+(?:[.,]\d+)?", item))
        words = {w for w in _stems(item) if not w.isdigit()}
        if numbers - digits and not numbers <= {str(i) for i, w in enumerate(_COUNTS) if w in text.lower()}:
            lost.append(item)
        elif words and not numbers:
            only_words.append((item, len(words & said) * 2 < len(words) + (len(words) == 2)))
    if len(only_words) > 2 and all(gone for _, gone in only_words):  # another language: the scene is described in English
        return lost
    return lost + [item for item, gone in only_words if gone]


_COUNTS = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve")


def plan(model, brief: Brief, request: str, shape: str = "16:9", seconds: int = 20, seed: int = 0, extra: str = "", cancel: Cancel | None = None) -> Scene | None:
    """The scene in modules. If it forgets something from the brief, it is written once more. None if the answer is unusable."""
    similar = [m for e in reversed(planner.closest(f"{request} {brief.wants}")) if e not in (_LIBRARY[2], _LIBRARY[8]) for m in _example_scene(e)]
    messages = [*PLAN_START, *similar, {"role": "user", "content": as_words(brief, shape, seconds) + extra}]
    best, lost = None, []
    for attempt in range(2):
        reply = model.chat(messages, seed=seed + attempt, temperature=0.3, max_tokens=1300, schema=_SCENE, cancel=cancel)
        try:
            found = json.loads(reply.text)
        except json.JSONDecodeError:
            break
        scene = Scene(found["title"], found["picture"], found["modules"], found["facts"])
        missing = forgotten(brief, " ".join(f'{m["shows"]} {m["say"]}' for m in scene.modules))
        if best is None or len(missing) < len(lost):
            best, lost = scene, missing
        if not missing:
            break
        messages = [*messages, {"role": "assistant", "content": reply.text},
                    {"role": "user", "content": "The brief asks for this, and your modules do not show it: " + "; ".join(missing) + ". Write the whole scene again and show it too."}]
    return best


# -- the builder ---------------------------------------------------------------------------------------------------------

def mistakes(step: dict, there: dict[str, str]) -> list[str]:
    """What cannot work in a module, in words that a model can act on."""
    names = set(there) | {n["name"].lower() for n in step["new"]}
    found = []

    def known(word: str) -> bool:
        word = re.sub(r"^(above|below|under|over|on|onto|inside|into|in|next to|left of|right of|top of|to|the) ", "", word.lower().strip())
        return bool(set(word.split()) & _SIDES) or word.startswith("between") or any(word == n or word in n or n in word for n in names)

    if not step["new"] and not step["chart"] and not step["happens"] and CHART not in there:
        found.append("Nothing happens in this part.")
    if step["chart"]:
        return found
    for h in step["happens"]:
        if not known(h["who"]):
            found.append(f'"{h["who"]}" is not on the stage.')
        if h["does"] in ("flows", "points", "moves") and h["to"] and not known(h["to"]):
            found.append(f'"{h["to"]}" is not on the stage.')
        if h["does"] in ("flows", "points", "moves", "turns") and not h["to"]:
            found.append(f'"{h["does"]}" needs a "to".')
    again = [n["name"] for n in step["new"] if n["name"].lower() in there]
    if again:
        found.append(f'{", ".join(again)} is on the stage already.')
    return list(dict.fromkeys(found))[:3]


def build(model, scene: Scene, seed: int = 0, cancel: Cancel | None = None, on_module: Callable[[int, int], None] = lambda number, all_: None) -> Storyboard | None:
    """All modules, one after the other. A module with a mistake is built once more, and the better one stays."""
    messages, there, steps = list(BUILD_START), {}, []
    for number, module in enumerate(scene.modules, 1):
        on_module(number, len(scene.modules))
        task = {"role": "user", "content": _task(scene.title, scene.picture, number, len(scene.modules), there, module)}
        best, wrong = None, []
        asked = [*messages, task]
        for attempt in range(2):
            reply = model.chat(asked, seed=seed + number + 50 * attempt, temperature=0.1 + 0.3 * attempt, max_tokens=420, schema=STEP, cancel=cancel)
            try:
                step = _complete(json.loads(reply.text))
            except json.JSONDecodeError:
                continue
            step["say"] = module["say"]  # the words belong to the planner
            problems = mistakes(step, there)
            if best is None or len(problems) < len(wrong):
                best, wrong = step, problems
            if not problems:
                break
            asked = [*messages, task, {"role": "assistant", "content": reply.text}, {"role": "user", "content": " ".join(problems) + " Build this part again."}]
        if best is None:
            return None
        messages += [task, {"role": "assistant", "content": json.dumps(planner._short(best), ensure_ascii=False)}]
        _after(there, best)
        steps.append(best)
    return Storyboard(scene.title, steps, scene.facts)
