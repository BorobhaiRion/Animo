"""Hand-made scenes that show the model how to explain a kind of topic.

Small models adapt a good example far better than they invent a layout. The two recipes
closest to the user's prompt are shown to the model before it writes.
"""

from __future__ import annotations

import difflib
import math
import re
from dataclasses import dataclass
from functools import cache
from pathlib import Path

FOLDER = Path(__file__).resolve().parents[2] / "prompts/kit/recipes"
_COMMON = set("a an and are as at be by can do does for from get gets how i if in into is it its make me my of on one or "
              "show that the their them this to two up us use was we what when where which who why will with you your "
              "explain step steps simple simply video work works".split())


@dataclass(frozen=True)
class Recipe:
    name: str
    question: str
    words: frozenset[str]
    code: str


def _stem(word: str) -> str:
    for ending in ("ations", "ation", "ings", "ing", "ies", "es", "ed", "s"):
        if word.endswith(ending) and len(word) - len(ending) >= 3:
            return word[: -len(ending)]
    return word


def words_of(text: str) -> frozenset[str]:
    stems = {w: _stem(w) for w in re.findall(r"[a-z]+|\d+", text.lower().replace("'s", ""))}
    return frozenset(s for w, s in stems.items() if w not in _COMMON and s not in _COMMON)


@cache
def all_recipes() -> tuple[Recipe, ...]:
    found = []
    for file in sorted(FOLDER.glob("*.py")):
        header, code = re.match(r'"""(.+?)"""\n(.*)', file.read_text("utf-8"), flags=re.S).groups()
        question, keywords = (part.strip() for part in header.split("|"))
        found.append(Recipe(file.stem, question, words_of(f"{question} {keywords}"), code))
    return tuple(found)


GENERAL = "how_to_steps"  # shows the most useful helpers, for when there is no second good match
STORY = "pictures_tell_a_story"  # the best start for a topic nobody has prepared: drawings that move


def closest(prompt: str, people: bool = False) -> list[Recipe]:
    """The two best matching recipes, best first. If nothing fits, two that suit almost any topic.

    With ``people``, the first is about the topic and the second shows how a stick figure is used.
    """
    scored = _scores(prompt)
    good = [r for score, r in scored if score >= 1.5]
    if people:
        with_person = [r for _, r in _scores(prompt + " person") if "stick_figure" in r.code]
        return [*[r for r in good if r not in with_person][:1], with_person[0]]
    general, story = (next(r for r in all_recipes() if r.name == name) for name in (GENERAL, STORY))
    if not good:
        return [story, general]
    return [good[0], good[1] if len(good) > 1 else general][: 1 if good[0] is general and len(good) == 1 else 2]


def _scores(prompt: str) -> list[tuple[float, Recipe]]:
    recipes, wanted = all_recipes(), words_of(prompt)
    rarity = {w: math.log(1 + len(recipes) / sum(w in r.words for r in recipes)) for w in wanted if any(w in r.words for r in recipes)}
    return sorted(((sum(rarity[w] for w in rarity if w in r.words), r) for r in recipes), key=lambda pair: -pair[0])


# What a scene is about: its words, its comments, and helpers whose name says it all.
_SAID = re.compile(r'"([^"\n]*)"|\'([^\'\n]*)\'|#(.*)|\b(wave|walk|jump|bars|pie|graph|timeline|cycle)\b')


def is_about(code: str, prompt: str) -> bool:
    """False if the scene has nothing in common with the request, which happens when a repair goes wrong."""
    wanted = [w for w in words_of(prompt) if len(w) > 2 or w.isdigit()]
    if len(wanted) < 2:  # too little to compare, or not in the Latin alphabet
        return True
    said = " ".join("".join(found) for found in _SAID.findall(code)).lower()
    return any(re.search(rf"(?<![a-z0-9]){re.escape(w[:5])}", said) for w in wanted)


def _core(code: str) -> list[str]:
    code = re.sub(r"```(?:python)?", "", code)
    return [line.strip() for line in code.splitlines() if line.strip() and not line.strip().startswith(("#", "from ", "import ", "class ", "def construct"))]


def is_copy(code: str, examples: list[str], prompt: str) -> bool:
    """True if the scene is one of the examples with next to nothing changed."""
    mine = _core(code)
    for example in examples:
        if mine and difflib.SequenceMatcher(None, mine, _core(example), autojunk=False).ratio() > 0.8:
            # Someone may really ask for the topic of an example. Then the copy is the right answer.
            title = re.search(r'title\("(.+?)"', example)
            topic = words_of(title[1] if title else "")
            return not topic or len(topic & words_of(prompt)) < len(topic) * 0.6
    return False
