"""The first step: read the request tightly, before anybody plans. What comes out is a brief that all later steps have to keep.

If something can be understood in two ways, or something is missing that nobody can guess, the user is asked first.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field

from .llm import ROOT
from .process import Cancel

_FOLDER = ROOT / "prompts/reader"
_EXAMPLES = json.loads((_FOLDER / "examples.json").read_text("utf-8"))
START = [{"role": "system", "content": (_FOLDER / "system.md").read_text("utf-8").strip()}, *(message for e in _EXAMPLES for message in (
    {"role": "user", "content": e["request"]}, {"role": "assistant", "content": json.dumps(e["answer"], ensure_ascii=False)}))]
KINDS = ("how it works", "why", "what it is", "calculation", "comparison", "steps", "data", "story")
MOST_QUESTIONS = 3


def _list(item: dict, most: int, least: int = 0) -> dict:
    return {"type": "array", "items": item, "minItems": least, "maxItems": most}


def _text(most: int, least: int = 2) -> dict:
    return {"type": "string", "minLength": least, "maxLength": most}


_QUESTION = {"type": "object", "required": ["question", "answers"], "additionalProperties": False, "properties": {"question": _text(140, 5), "answers": _list(_text(60), 4)}}
_FIELDS = {"wants": _text(320, 5), "kind": {"enum": list(KINDS)}, "must_show": _list(_text(90, 1), 10, 1), "avoid": _list(_text(60), 4), "for_whom": {"enum": ["children", "everybody", "experts"]},
           "other_meanings": _list(_text(60), 4), "missing": _list(_text(90), 3), "questions": _list(_QUESTION, MOST_QUESTIONS)}
SCHEMA = {"type": "object", "required": list(_FIELDS), "additionalProperties": False, "properties": _FIELDS}


@dataclass
class Brief:
    """What the user wants, in a form that a program can check."""
    wants: str
    kind: str = "how it works"
    must_show: list[str] = field(default_factory=list)
    avoid: list[str] = field(default_factory=list)
    for_whom: str = "everybody"
    questions: list[dict] = field(default_factory=list)
    seconds: float = 0

    def to_json(self) -> dict:
        return asdict(self)


def read(model, prompt: str, answers: list[dict] | None = None, pictures: str = "", cancel: Cancel | None = None) -> Brief | None:
    """None if the answer cannot be used. The video is then planned from the request itself."""
    if not answers and not pictures and (word := _without_subject(prompt)):
        question = f'What do you mean by "{word}"?' if word != "?" else "What should the video be about?"
        return Brief(prompt, questions=[{"question": question, "answers": []}])
    if not answers and not pictures and (word := _only_an_unclear_word(prompt)):
        return Brief(prompt, questions=[{"question": f'What do you mean by "{word}"?', "answers": _MEANINGS[_singular(word)]}])
    request = prompt + pictures
    if answers:
        request += "\n\nYou asked, and the user answered:\n" + "\n".join(f'- {a["question"]} {a["answer"]}' for a in answers) + "\nNow everything is clear. Ask nothing more."
    reply = model.chat([*START, {"role": "user", "content": request}], temperature=0, max_tokens=700, schema=SCHEMA, cancel=cancel)
    try:
        found = json.loads(reply.text)
    except json.JSONDecodeError:
        return None
    unclear = len(set(map(str.lower, found["other_meanings"]))) > 1 or bool(found["missing"])
    questions = [_tidy(q, prompt) for q in found["questions"]] if unclear and not answers else []
    return Brief(found["wants"], found["kind"], _numbers_too(prompt, found["must_show"]), found["avoid"], found["for_whom"], questions, round(reply.seconds, 1))


_POINTING = frozenset("it its this that these those they them their he she him her one ones thing things stuff something".split())
_ASKING = frozenset("a an the and or of to in on at is are was were do does did how what why when where who which can could would should will please me my i we us you your for about with from by as be "
                    "explain show make create animate draw tell compare describe give want need video animation clip film movie short nice cool good new some works work happens happen looks look doing done".split())
_NO_ANSWER = re.compile(r"^(provide|specify|enter|write|tell|please|other|another|something else|none|type)\b|\bspecify\b", re.I)


def _without_subject(prompt: str) -> str | None:
    """ "Compare them" says nothing about who is meant. Small models then take something from their instructions, so this is not left to them."""
    words = re.findall(r"[^\W_]+", prompt.lower())
    if any(w not in _POINTING and w not in _ASKING for w in words):
        return None
    return next((w for w in words if w in _POINTING), "?")


_MEANINGS: dict[str, list[str]] = json.loads((_FOLDER / "meanings.json").read_text("utf-8"))["words"]


def _singular(word: str) -> str:
    word = word.lower()
    return next((w for w in (word, re.sub(r"s$", "", word), re.sub(r"es$", "", word), re.sub(r"ies$", "y", word)) if w in _MEANINGS), word)


def _only_an_unclear_word(prompt: str) -> str | None:
    """ "Explain transformers" could be about three things, and small models know only some of them. One more word, such as "AI transformers", makes it clear."""
    words = [w for w in re.findall(r"[^\W_]+", prompt) if w.lower() not in _ASKING and w.lower() not in _POINTING]
    return words[0] if len(words) == 1 and _singular(words[0]) in _MEANINGS else None


def _words(text: str) -> set[str]:
    return {re.sub(r"s$", "", w) for w in re.findall(r"[a-z]{4,}", text.lower())} - _ASKING


_FROM_EXAMPLES = {w for e in _EXAMPLES for w in _words(e["request"])}


def _tidy(question: dict, prompt: str) -> dict:
    """Only answers that say something: not "Please specify", and nothing that comes from the examples in the instructions."""
    foreign = _FROM_EXAMPLES - _words(prompt)
    answers = [a.strip() for a in question["answers"] if a.strip() and not _NO_ANSWER.search(a.strip()) and not _words(a) & foreign]
    return {"question": question["question"].strip(), "answers": list(dict.fromkeys(answers))}


def _numbers_too(prompt: str, shown: list[str]) -> list[str]:
    """Small models lose numbers now and then. Every number of the user belongs to what must be shown."""
    said = " ".join(shown)
    lost = [n for n in dict.fromkeys(re.findall(r"(?<![\w.])\d+(?:[.,]\d+)?%?", prompt)) if not re.search(rf"(?<!\d){re.escape(n)}(?!\d)", said)]
    return shown + [f"the number {n}" for n in lost][:4]
