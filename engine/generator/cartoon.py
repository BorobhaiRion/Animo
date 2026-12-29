"""The fun way to explain: a short cartoon with characters, speech bubbles and a punchline. The AI writes the script by filling in a form, and
``clawkit/story.py`` draws and moves it. The facts stay true; only the way they are told is different.
"""

from __future__ import annotations

import json
import re

from clawkit_words import drawing_for, meant

from .llm import ROOT
from .planner import Storyboard, _list, _object, _text
from .process import Cancel

_FOLDER = ROOT / "prompts/fun"
EXAMPLES = json.loads((_FOLDER / "examples.json").read_text("utf-8"))
START = [{"role": "system", "content": (_FOLDER / "system.md").read_text("utf-8").strip()}, *(m for e in EXAMPLES for m in (
    {"role": "user", "content": e["question"]}, {"role": "assistant", "content": json.dumps(e["answer"], ensure_ascii=False)}))]
DOES = ("comes", "talks", "crashes", "hits", "chases", "eats", "throws", "hugs", "rises", "sinks", "grows", "shrinks", "explodes", "becomes", "multiplies", "dances", "faints", "flies away", "shakes", "sleeps")  # the same as in clawkit/story.py
FEELS = ("happy", "sad", "scared", "angry", "surprised", "proud", "in love", "sleepy", "calm")
PLACES = ("nature", "city", "sea", "space", "night", "home", "desert", "snow", "body", "volcano")
_ONLY = {  # small models like to put everything into space or into a body
    "space": r"space|planet|moon|\bsun\b|stars?\b|orbit|asteroid|comet|rocket|galax|astronaut|satellite|black hole|gravity", "body": r"body|blood|heart|stomach|germ|virus|bacteri|cell|teeth|tooth|brain|lung|muscle|bone|skin|vaccin|nerve|immune|digest",
    "snow": r"snow|ice\b|cold|winter|freez|glacier|polar|penguin|avalanche", "volcano": r"volcan|lava|magma|erupt", "desert": r"desert|sand|cactus|camel|dry|drought|pyramid", "sea": r"sea\b|ocean|water|fish|whale|shark|ship|boat|wave|coral|tide|float|sink"}
_ON_LAND = re.compile(r"dinosaur|sauropod|t-rex|tree|plant|grass|flower|dog|cat\b|cow|horse|person|house|car\b|mouse|bread|volcano", re.I)
_SAD = re.compile(r"\b(die[sd]?|dead|death|extinct\w*|gone forever|war|kill\w*|empty|starv\w*)\b", re.I)  # confetti would be out of place
_LIKE = {"dust": "brown cloud", "speck": "brown cloud", "smoke": "grey cloud", "ash": "grey cloud", "gas": "green cloud", "steam": "white cloud", "vapor": "white cloud", "vapour": "white cloud", "acid": "green droplet", "lava": "fire", "magma": "fire", "heat": "fire",
         "air": "wind", "mucus": "green droplet", "pressure": "wind", "sunlight": "sun", "light": "light bulb", "gravity": "magnet"}  # nobody can draw dust, but everybody knows a little brown cloud
_NEEDS_TWO = ("hits", "chases", "eats", "hugs")
_GONE = {"eats": "to", "explodes": "who", "flies away": "who"}


def _schema(least: int, most: int) -> dict:
    return _object(facts=_list(_text(170, 3), 1, 3), idea=_text(200, 10), title=_text(44, 3),
                   cast=_list(_object(name=_text(16, 1), draw=_text(30, 2), size={"enum": ["small", "medium", "big"]}), 2, 4), place={"enum": list(PLACES)},
                   beats=_list(_object(say=_text(110, 4), who=_text(16, 1), does={"enum": list(DOES)}, to=_text(16), **{"with": _text(24)}, feels={"enum": list(FEELS)}, shouts=_text(36)), least, most))


def beats_for(seconds: int) -> tuple[int, int]:
    return (3, 3) if seconds <= 10 else (4, 5) if seconds <= 20 else (5, 6)


def plan(model, prompt: str, seconds: int = 20, seed: int = 0, cancel: Cancel | None = None, extra: str = "", photos: tuple = (), liked: list[dict] | None = None) -> Storyboard | None:
    """A script for the idea, or None if the answer is unusable. If the program finds weak places in it, the AI writes it once more, and the better one stays."""
    model.use(START)
    least, most = beats_for(seconds)
    best, wrong = None, None
    for number in range(2):
        hint = f"\nAn earlier script had these faults: {'; '.join(wrong[:3])}. Write a better one." if wrong else ""
        liked_too = [m for e in liked or [] for m in ({"role": "user", "content": e["question"]}, {"role": "assistant", "content": json.dumps(e["answer"], ensure_ascii=False)})]
        reply = model.chat([*START, *liked_too, {"role": "user", "content": f"{prompt}{extra}{hint}"}], seed=seed + 17 * number, temperature=0.6, max_tokens=1100, schema=_schema(least, most), cancel=cancel)
        try:
            form = json.loads(reply.text)
        except json.JSONDecodeError:  # cut off in the middle
            continue
        found = weak(form, photos)
        if best is None or len(found) < len(wrong):
            best, wrong = form, found
        if not wrong:
            break
    return board(best, photos) if best else None


def _find(name: str, cast: list[dict]) -> dict | None:
    name = name.lower().strip()
    return next((c for c in cast if c["name"].lower() == name), None) or next((c for c in cast if name and (name in c["name"].lower() or c["name"].lower() in name or name == c["draw"].lower())), None)


def weak(form: dict, photos: tuple = ()) -> list[str]:
    """What is certainly weak in a script, found without any AI."""
    cast, beats, found = form["cast"], form["beats"], []
    around = " ".join([form["title"], *form["facts"]])
    found += [f"nobody can draw \"{c['draw']}\", use an everyday thing" for c in cast if c["draw"].lower() not in photos and c["draw"].lower() not in _LIKE and not drawing_for(meant(c["draw"], around))]
    if len({c["name"].lower() for c in cast}) < len(cast):
        found.append("two characters have the same name")
    if len({b["does"] for b in beats}) < min(3, len(beats)):
        found.append("the same thing happens again and again")
    gone: set[str] = set()
    for b in beats:
        who, to = _find(b["who"], cast), _find(b["to"], cast)
        if who is None:
            found.append(f"{b['who']} is not in the cast")
            continue
        if who["name"] in gone:
            found.append(f"{who['name']} is gone already and cannot do anything")
        if b["does"] in _NEEDS_TWO and (to is None or to is who):
            found.append(f"{who['name']} {b['does']} nobody")
        if b["does"] == "becomes" and not drawing_for(b["with"]):
            found.append(f"nobody can draw \"{b['with']}\"")
        if b["does"] in _GONE and (left := {"who": who, "to": to}[_GONE[b["does"]]]):
            gone.add(left["name"])
    idle = [c["name"] for c in cast if not any(c in (_find(b["who"], cast), _find(b["to"], cast)) for b in beats)]
    return found + [f"{name} does nothing" for name in idle]


def board(form: dict, photos: tuple = ()) -> Storyboard:
    """The script as a plan that the rest of the app understands. Small mistakes are put right here."""
    form = json.loads(json.dumps(form))
    for c in form["cast"]:
        if c["draw"].lower() not in photos and not drawing_for(c["draw"]) or c["draw"].lower() in ("dust", "heat", "steam", "gas"):
            c["draw"] = next((like for w in re.findall(r"[a-z]+", f"{c['draw']} {c['name']}".lower()) if (like := _LIKE.get(w))), c["draw"])
    around = " ".join([form["title"], *form["facts"]])
    for c in form["cast"]:
        c["draw"] = c["draw"] if c["draw"].lower() in photos else meant(c["draw"], around)
    names: dict[str, dict] = {}
    for c in form["cast"]:
        names.setdefault(c["name"].lower(), c)
    cast = list(names.values())
    said: set[str] = set()
    gone: set[str] = set()
    for b in form["beats"]:
        who, to = _find(b["who"], cast) or cast[0], _find(b["to"], cast)
        if who["name"] in gone and to and to["name"] not in gone:
            who, to = to, None
        gone.discard(who["name"])
        b["who"], b["to"] = who["name"], to["name"] if to and to is not who and to["name"] not in gone else ""
        if b["does"] in _NEEDS_TWO and not b["to"]:
            b["does"] = "shakes" if b["does"] in ("hits", "chases") else "dances"
        if b["does"] == "becomes" and not drawing_for(b["with"]):
            b["does"] = "shakes"
        words = re.sub(r"\W+", "", b["shouts"]).lower()
        if not words or words in said or words == re.sub(r"\W+", "", b["say"]).lower():  # the same joke twice is no joke
            b["shouts"] = ""
        said.add(words)
        if b["does"] in _GONE:
            gone.add({"who": b["who"], "to": b["to"]}[_GONE[b["does"]]])
    about = " ".join([around, *(b["say"] for b in form["beats"]), *(c["draw"] for c in cast)])
    fits = lambda place: re.search(_ONLY[place], about, re.I) is not None  # noqa: E731
    if form["place"] in _ONLY and not fits(form["place"]) or form["place"] == "space" and any(_ON_LAND.search(c["draw"]) for c in cast):
        form["place"] = next((p for p in ("volcano", "desert", "sea") if fits(p) and p != form["place"]), "nature")
    acting = {n for b in form["beats"] for n in (b["who"], b["to"])}
    form["cast"] = [c for c in cast if c["name"] in acting]
    given = {"cast": [(c["name"], c["draw"], c["size"]) for c in form["cast"]], "place": form["place"], "beats": [{k: b[k] for k in ("who", "does", "to", "with", "feels", "shouts") if b[k]} for b in form["beats"]]}
    if _SAD.search(form["beats"][-1]["say"]):
        given["party"] = False
    steps = [{"new": [], "chart": {"kind": "show", "part": "story", "with": given} if i == 0 else None, "say": b["say"], "happens": []} for i, b in enumerate(form["beats"])]
    return Storyboard(form["title"], steps, form["facts"], 0, {**form, "part": "story"})
