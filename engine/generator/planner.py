"""The first of the models that take turns: a general one decides what is true, who is on the stage, and what happens there."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from clawkit_words import all_names

from .llm import ROOT
from .process import Cancel

_FOLDER = ROOT / "prompts/planner"
EXAMPLES = json.loads((_FOLDER / "examples.json").read_text("utf-8"))
START = [{"role": "system", "content": (_FOLDER / "system.md").read_text("utf-8").strip()}, *(message for e in EXAMPLES for message in (
    {"role": "user", "content": e["question"]}, {"role": "assistant", "content": json.dumps(e["answer"], ensure_ascii=False)}))]
LIBRARY = json.loads((_FOLDER / "library.json").read_text("utf-8"))  # good plans for many kinds of questions
DOES = ("moves", "flows", "points", "turns", "connects", "spins", "grows", "shrinks", "glows", "shakes", "leaves")
SIZES = ("tiny", "small", "medium", "large", "huge")


def with_word(title: str, word: str) -> str:
    """ "Evaporation: from wet to dry". The AI names the scientific word in its own field, and the program puts it where everybody sees it. As a rule among others, it was forgotten."""
    word = " ".join(word.split()).strip(" .")
    if not word or len(word.split()) > 3 or word.lower() in ("none", "unknown", "n/a", "science") or word.lower()[:6] in title.lower() or len(word) + len(title) > 46:
        return title
    return f"{word[:1].upper()}{word[1:]}: {title[:1].lower() if title.split()[0].lower() in ('the', 'a', 'an', 'how', 'why', 'from', 'what', 'where', 'when') else title[:1]}{title[1:]}"


def _text(most: int, least: int = 0) -> dict:
    return {"type": "string", "minLength": least, "maxLength": most}


def _object(_may_miss: tuple = (), **fields) -> dict:
    """Fields that are usually empty may be left out. That makes a plan a third shorter, so it is ready sooner."""
    return {"type": "object", "required": [f for f in fields if f not in _may_miss], "additionalProperties": False, "properties": fields}


def _list(item: dict, least: int, most: int) -> dict:
    return {"type": "array", "items": item, "minItems": least, "maxItems": most}


_NUMBER = {"type": "number"}
_SERIES = _list(_object(name=_text(20, 1), values=_list(_NUMBER, 2, 12)), 1, 3)
_SIDE = _object(name=_text(22, 1), draw=_text(30, 2), push={"enum": ["few", "some", "many"]})
_CHART = {"anyOf": [
    _object(kind={"enum": ["bars", "pie"]}, labels=_list(_text(22, 1), 2, 8), values=_list(_NUMBER, 2, 8)),
    _object(kind={"const": "line"}, points=_list(_list(_NUMBER, 2, 2), 2, 8), x=_text(20), y=_text(20)),
    _object(kind={"const": "formula"}, latex=_text(90, 1)),
    _object(kind={"const": "timeline"}, events=_list(_object(when=_text(14, 1), what=_text(40, 1)), 1, 6)),
    _object(kind={"const": "grid"}, rows={"type": "integer", "minimum": 1, "maximum": 14}, columns={"type": "integer", "minimum": 1, "maximum": 14}),
    _object(("unit",), kind={"const": "trend"}, labels=_list(_text(14, 1), 3, 12), series=_SERIES, unit=_text(10)),
    _object(("unit",), kind={"const": "groups"}, labels=_list(_text(18, 1), 2, 6), series=_SERIES, unit=_text(10)),
    _object(kind={"const": "table"}, headers=_list(_text(20, 1), 2, 5), rows=_list(_list(_text(28), 2, 5), 1, 8)),
    _object(kind={"const": "loop"}, places=_list(_object(name=_text(18, 1), draw=_text(30, 2), sends=_text(22, 2)), 2, 4)),
    _object(kind={"const": "pressure"}, left=_SIDE, right=_SIDE, wall=_text(22, 1), open={"type": "boolean"}),
]}
STEP = _object(
    ("chart", "happens"),
    new=_list(_object(("words", "count"), name=_text(18, 1), draw=_text(110, 2), at=_text(36, 2), size={"enum": list(SIZES)}, words=_text(28), count={"type": "integer", "minimum": 2, "maximum": 12}), 0, 4),
    chart=_CHART, say=_text(120, 4),
    happens=_list(_object(("to", "with"), who=_text(18, 1), does={"enum": list(DOES)}, to=_text(40, 1), **{"with": _text(20, 1)}), 1, 3))
_ANY_CHART = {"anyOf": [*_CHART["anyOf"], _object(kind={"const": "show"}, part={"enum": ["way", "mix", "forces", "barrier", "race", "zoom"]}, **{"with": {"type": "object"}})]}
_ANY_STEP = {**STEP, "properties": {**STEP["properties"], "chart": _ANY_CHART}}
SCHEMA = _object(facts=_list(_text(170, 3), 1, 4), title=_text(50, 3), steps=_list(_ANY_STEP, 2, 6))
_FIRST = _object(facts=_list(_text(170, 3), 1, 4), picture=_text(220, 20), title=_text(50, 3), steps=_list(STEP, 3, 6), scientific_word=_text(24))  # what one sees is decided before the steps
_COMMON = frozenset("a an the and or of to in on at is are do does did how what why when who which i my me you your we it its they this that with for from by as be can could would should happens happen work works make makes "
                    "video about seconds explain show simply simple please".split())


def _complete(step: dict) -> dict:
    """The step with every field, so nobody else has to think about what was left out."""
    return {"new": [{"words": "", "count": 1, **n} for n in step.get("new", [])], "chart": step.get("chart"), "say": step["say"],
            "happens": [{"to": "", "with": "", **h} for h in step.get("happens", [])]}


@dataclass
class Storyboard:
    title: str
    steps: list[dict]
    facts: list[str] = field(default_factory=list)
    seconds: float = 0
    form: dict | None = None  # the filled-in form, if it is a ready-made way to explain
    how: dict = field(default_factory=dict)  # what the user wants for the whole video: "pace" and "labels"

    def lines(self) -> list[str]:
        """What people read while they wait, and can change before the video is made."""
        return [s["say"] for s in self.steps]


def _short(step: dict) -> dict:
    """The step as the model writes it, without what is empty."""
    return {k: v for k, v in {"new": [{f: x for f, x in n.items() if x not in ("", 1)} for n in step["new"]], "chart": step["chart"], "say": step["say"],
                              "happens": [{f: x for f, x in h.items() if x} for h in step["happens"]]}.items() if v or k == "new"}


def _stems(text: str) -> set[str]:
    return {re.sub(r"(ing|ed|es|s)$", "", w) if len(w) > 4 else re.sub(r"s$", "", w) if len(w) > 3 else w for w in re.findall(r"[a-z]+|\d", text.lower())} - _COMMON


def closest(prompt: str, most: int = 2) -> list[dict]:
    """The plans for similar questions. Small models learn more from a good example than from any rule."""
    said = _stems(prompt)
    if len(said) > 3:  # numbers alone do not make a story about 3 balloons a calculation
        said -= set("0123456789")
    marks = []
    for number, entry in enumerate(LIBRARY):
        about = _stems(entry["question"].split(" (")[0])
        marks.append((len(said & _stems(entry["like"])) + 1.5 * len(said & about), -number))
    best = sorted(marks, reverse=True)[:most]
    return [LIBRARY[-number] for mark, number in best if mark > 0] or [LIBRARY[0], LIBRARY[2]]  # one why and one how


def plan(model, prompt: str, shape: str = "16:9", seconds: int = 20, seed: int = 0, extra: str = "", cancel: Cancel | None = None, liked: list[dict] | None = None) -> Storyboard | None:
    """None if the answer is unusable. The video is then made without a planner."""
    similar = [message for e in reversed([*(liked or []), *closest(prompt)][:2]) for message in (  # the closest one last, right before the question. What the user liked is best
        {"role": "user", "content": e["question"]}, {"role": "assistant", "content": json.dumps(e["answer"], ensure_ascii=False)})]
    messages = [*START, *similar, {"role": "user", "content": f"{prompt} ({shape} video, about {seconds} seconds){extra}"}]
    reply = model.chat(messages, seed=seed, temperature=0.3, max_tokens=1600, schema=_FIRST, cancel=cancel)
    try:
        data = json.loads(reply.text)
    except json.JSONDecodeError:  # cut off in the middle
        return None
    return Storyboard(with_word(data["title"], data.get("scientific_word", "")), [_complete(s) for s in data["steps"]], data["facts"], round(reply.seconds, 1))


def change(model, board: Storyboard, wish: str, prompt: str, shape: str, seed: int = 0, cancel: Cancel | None = None) -> Storyboard | None:
    """The same plan with what the user wants to be different. Most of it stays, so the model is quick: it repeats what it reads."""
    answer = {"facts": board.facts, "title": board.title, "steps": [_short(s) for s in board.steps]}
    messages = [*START, {"role": "user", "content": f"{prompt} ({shape} video)"}, {"role": "assistant", "content": json.dumps(answer, ensure_ascii=False)},
                {"role": "user", "content": f"The user has seen the video and wants this change: {wish}\n\nWrite the whole plan again with this change. A colour belongs into \"draw\", for example \"red virus\". "
                                            "Keep everything else word for word."}]
    reply = model.chat(messages, seed=seed, temperature=0.2, max_tokens=1500, schema=SCHEMA, cancel=cancel)
    try:
        data = json.loads(reply.text)
    except json.JSONDecodeError:
        return None
    return Storyboard(data["title"], [_complete(s) for s in data["steps"]], data["facts"], round(reply.seconds, 1))


def points(model, title: str, wish: str, sentences: list[tuple[str, str]], most: int, cancel: Cancel | None = None) -> list[str]:
    """The sentences of a text that a video needs. The model only names their numbers, so every one stays as the author wrote it."""
    if len(sentences) <= 2:
        return [s for _, s in sentences]
    lines, before = [], None
    for i, (heading, sentence) in enumerate(sentences, 1):
        if heading and heading != before:
            lines.append(f"[{heading}]")
        before = heading
        lines.append(f"{i}. {sentence}")
    ask = ("\n".join(lines) + f'\n\nThese are sentences from the text "{title}". A teacher makes a short animated video about it. The task: {wish}\n'
           f"Which {min(most, len(sentences))} sentences tell the whole story, from the beginning to the answer? Choose sentences that explain what, why and how, that a picture can show, "
           "and that can be understood without the others. Leave out how to install, contact or pay for something, opinions, and details. Answer with their numbers in order.")
    schema = _object(numbers=_list({"type": "integer", "minimum": 1, "maximum": len(sentences)}, 2, most))
    reply = model.chat([{"role": "user", "content": ask}], temperature=0, max_tokens=60, schema=schema, cancel=cancel)
    try:
        chosen = sorted({n for n in json.loads(reply.text)["numbers"] if 1 <= n <= len(sentences)})
    except json.JSONDecodeError:
        return []
    return [sentences[n - 1][1] for n in chosen]


def in_language(model, board: Storyboard, sample: str, cancel: Cancel | None = None) -> Storyboard:
    """The sentences of a plan in the language of the user's text. A sentence whose numbers or names changed stays as it was."""
    from .data import is_time, same_numbers

    says = [board.title, *(s["say"] for s in board.steps)]
    ask = (f"Here is a text:\n{sample[:500]}\n\nTranslate each of these English sentences into the language of that text. Write whole, natural sentences. "
           "Keep every number and every name exactly as it is.\n" + json.dumps({f"s{i}": s for i, s in enumerate(says)}, ensure_ascii=False))
    reply = model.chat([{"role": "user", "content": ask}], temperature=0, max_tokens=700, schema=_object(**{f"s{i}": _text(170, 1) for i in range(len(says))}), cancel=cancel)
    try:
        found = json.loads(reply.text)
        new = [found[f"s{i}"] for i in range(len(says))]
    except json.JSONDecodeError:
        return board
    labels = [name for s in board.steps for c in [s["chart"] or {}] for name in [*c.get("labels", []), *(row[0] for row in c.get("rows", []))] if any(x.isdigit() for x in name) or not is_time([name] * 2)]  # "Dec" may become "Dezember"
    keep = [b if b.strip() and same_numbers(a, b) and all(name in b for name in labels if name in a) else a for a, b in zip(says, new)]
    return Storyboard(keep[0][:50], [{**s, "say": say} for s, say in zip(board.steps, keep[1:])], board.facts, board.seconds)


def correct(model, board: Storyboard, number: int, seen: str, problem: str, prompt: str, shape: str, seed: int = 0, cancel: Cancel | None = None) -> dict | None:
    """One step again, because the checker saw a mistake in it."""
    answer = {"facts": board.facts, "title": board.title, "steps": [_short(s) for s in board.steps]}
    messages = [*START, {"role": "user", "content": f"{prompt} ({shape} video)"}, {"role": "assistant", "content": json.dumps(answer, ensure_ascii=False)},
                {"role": "user", "content": f"A viewer looked at step {number} and saw: {seen}\nThe mistake: {problem}\n\nWrite only step {number} again, as one JSON object, so that "
                                            "everybody understands it. Remember which things are already on the stage."}]
    reply = model.chat(messages, seed=seed, temperature=0.4, max_tokens=500, schema=STEP, cancel=cancel)
    try:
        return _complete(json.loads(reply.text))
    except json.JSONDecodeError:
        return None


_NOTHING = "nothing fits"


def choose_drawing(model, wish: str, question: str, cancel: Cancel | None = None) -> str | None:
    """The ready drawing that shows something best. The model can only answer with a name that exists, or that nothing fits."""
    names = sorted(all_names())
    if not names:
        return None
    messages = [{"role": "system", "content": "You choose pictures for a children's book from a large box of small colour drawings. You know which everyday things are in it."},
                {"role": "user", "content": f'We need a picture of: {wish}\nIt is for the question: {question}\n\nWhich drawing from the box would people recognise as "{wish}"? '
                                            f'If none would, answer "{_NOTHING}". Something that only has to do with it is wrong: a grey heart is no artery, and a bank is no loan.\n'
                                            'Then say honestly whether the drawing really is that thing.'}]
    reply = model.chat(messages, temperature=0, max_tokens=36, schema=_object(drawing={"enum": [_NOTHING, *names]}, is_that_thing={"type": "boolean"}), cancel=cancel)
    try:
        answer = json.loads(reply.text)
        return answer["drawing"] if answer["is_that_thing"] and answer["drawing"] != _NOTHING else None
    except (json.JSONDecodeError, KeyError):
        return None
