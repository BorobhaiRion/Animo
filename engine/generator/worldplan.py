"""Whether a 3D world shows the answer, and what happens in it. The words of the question lead to one world. The AI writes the sentences and chooses a look
of this world for each one, or says that it does not fit. It never writes a number, a place or code.
"""

from __future__ import annotations

import functools
import json
import re

from .llm import ROOT
from .mechanism import _COUNTS, _told
from .planner import Storyboard, _list, _object, _text, with_word
from .process import Cancel
from .worlds import WORLDS

_FOLDER = ROOT / "prompts/worlds"
EXAMPLES = json.loads((_FOLDER / "examples.json").read_text("utf-8"))
_ABOUT = {  # the words that lead to a world. More of them win, and a word of the second kind counts for less
    "space": (r"planets?|moon|orbits?|solar system|eclipses?|black holes?|galax(?:y|ies)|milky way|jupiter|saturn|mars|venus|mercury|seasons?|day and night|astronauts?|outer space|universe|full moon|equator|the sun|leap years?", r"sun|earth|stars?|space|summer|winter|year"),
    "blood": (r"blood|bleed\w*|virus(?:es)?|bacteri\w+|germs?|vaccin\w*|immune|infections?|white (?:blood )?cells?|red (?:blood )?cells?|antibiotics?|clot\w*|cholesterol|arter(?:y|ies)|veins?|wounds?|flu|fever|heart attack|heal\w*|oxygen|bruis\w*", r"sick|ill|body|oxygen|cut|disease"),
    "sea": (r"sea|seas|oceans?|tides?|waves?|icebergs?|whales?|coral\w*|reefs?|ships?|boats?|deep sea|tsunamis?|submarines?|float\w*|sink\w*", r"fish|water|salt|island|beach|ice"),
    "land": (r"rain\w*|clouds?|thunder\w*|lightning|snow\w*|winds?|storms?|weather|rainbows?|sunsets?|sunrises?|volcano\w*|erupt\w*|lava|earthquakes?|mountains?|rivers?|deserts?|sky|water cycle|hurricanes?|tornado\w*|fog|hail|avalanches?", r"hot|cold|air|sun|ground"),
    "particles": (r"melt\w*|freez\w*|boil\w*|evaporat\w*|steam|solids?|liquids?|gas(?:es)?|particles?|molecules?|atoms?|electric\w*|electrons?|current|conduct\w*|diffusion|dissolv\w*|temperature|perfume|smells?|pressure|expands?|popcorn|hot[- ]air balloons?|states? of matter|(?:feels?|stays?) (?:cold|warm|hot)\w*", r"heat|hot|cold|ice|metal|air|balloon|wire"),
}
_NOT = {"sea": r"wave of the hand|sound wave|light wave|radio|microwave|shock ?wave|brain wave|tidal lung|relation\w*ship|friendship|ownership", "land": r"brain|cloud (?:comput|stor)\w*|the cloud|data", "blood": r"computer virus|software", "particles": r"current (?:events|account)|market|gas station|electricity bill",
        "space": r"mars bar|film stars?|rock stars?|star wars|office|backspace|disk space"}
_ABOUT |= {name: (w["words"], w["faint"]) for name, w in WORLDS.items() if "words" in w}
_NOT |= {name: w["not"] for name, w in WORLDS.items() if "not" in w}
EXAMPLES |= {name: w["example"] for name, w in WORLDS.items() if "example" in w}
_HOSTS = {name: w.get("host", "girl") for name, w in WORLDS.items()} | {"space": "girl", "blood": "doctor", "sea": "boy", "land": "farmer", "particles": "scientist"}


def closest(prompt: str) -> str | None:
    """The world that the words of the question point to."""
    if _COUNTS.search(prompt):  # a number or a chart answers this better
        return None
    said, marks = prompt.lower(), {}
    for name, (clear, faint) in _ABOUT.items():
        if name in _NOT and re.search(rf"\b(?:{_NOT[name]})\b", said):
            continue
        strong = len(set(re.findall(rf"\b(?:{clear})\b", said)))
        if strong:
            marks[name] = 3 * strong + ("model" in WORLDS[name]) + len(set(re.findall(rf"\b(?:{faint})\b", said)))
    return max(marks, key=marks.get) if marks else None


@functools.cache
def things(world: str) -> tuple[str, ...]:
    """What can get a label. The same names as in ``engine/worlds/spots.js`` or in the module of a model."""
    if own := WORLDS[world].get("things"):
        return tuple(own)
    return {"space": ("Sun", "Earth", "Moon", "Mars", "Jupiter", "Saturn", "Venus", "Mercury", "black hole", "day", "night", "axis"),
            "blood": ("red blood cell", "white blood cell", "virus", "bacteria", "fat", "wound", "clot"), "sea": ("whale", "iceberg", "ice under water", "boat", "coral", "fish", "sea floor", "sea level"),
            "land": ("cloud", "volcano", "lava", "ash", "river", "mountain", "Sun", "rain"), "particles": ("particles", "other particles", "electrons", "lid")}[world]


@functools.cache
def _start(world: str) -> tuple:
    about = WORLDS[world]
    looks = "\n".join(f'- "{name}": {look["shows"]}' for name, look in about["looks"].items())
    system = (_FOLDER / "system.md").read_text("utf-8").strip().replace("{world}", about["for"]).replace("{looks}", looks)
    return ({"role": "system", "content": system}, *_told(EXAMPLES[world]))


def start(world: str) -> list[dict]:
    return list(_start(world))


@functools.cache
def schema(world: str) -> dict:
    step = _object(say=_text(130, 4), look={"enum": list(WORLDS[world]["looks"])}, names=_list(_object(thing={"enum": list(things(world))}, name=_text(26, 2)), 0, 3), comment=_text(30))
    return _object(facts=_list(_text(170, 3), 1, 3), see=_text(140, 3), fits={"enum": ["yes", "no"]}, title=_text(46, 3), steps=_list(step, 3, 5))


def plan(model, world: str, prompt: str, seed: int = 0, cancel: Cancel | None = None, extra: str = "", host: bool = True) -> Storyboard | None:
    """A plan in this world, or None if the world does not show the answer."""
    reply = model.chat([*start(world), {"role": "user", "content": prompt + extra}], seed=seed, temperature=0.3, max_tokens=900, schema=schema(world), cancel=cancel)
    try:
        form = json.loads(reply.text)
    except json.JSONDecodeError:  # cut off in the middle
        return None
    if form["fits"] == "no" and not any(re.search(rf"\b{re.escape(t)}s?\b", prompt, re.I) for t in things(world)):  # small models are too careful. A question about black holes fits to a black hole
        return None
    board = build({**form, "part": "world", "world": world, "host": _HOSTS[world] if host else ""})
    if board:
        board.seconds = round(reply.seconds, 1)
    return board


def build(form: dict) -> Storyboard | None:
    """The plan for a filled-in form. If the look stays the same for several sentences, the camera moves instead (``worlds.js``)."""
    steps, known = form["steps"], WORLDS[form["world"]]["looks"]
    steps = [s for s in steps if s["look"] in known]
    if len(steps) < 2:
        return None
    said: set[str] = set()
    says = []
    for s in steps:
        words = re.sub(r"\W+", " ", s["comment"]).strip().lower()
        says.append("" if words in said or words and words in s["say"].lower() else s["comment"].strip())  # the same remark twice is no joke
        said.add(words)
    labels = [list(dict.fromkeys((n["thing"], n["name"].strip()) for n in s["names"] if n["name"].strip()))[:3] for s in steps]
    given = {"name": form["world"], "looks": [s["look"] for s in steps], "labels": labels}
    if form.get("host"):
        given |= {"host": form["host"], "says": says}
    chart = {"kind": "show", "part": "world", "with": given}
    return Storyboard(with_word(form["title"], form.get("scientific_word", "")), [{"new": [], "chart": chart if i == 0 else None, "say": s["say"], "happens": []} for i, s in enumerate(steps)], form["facts"], 0, form)
