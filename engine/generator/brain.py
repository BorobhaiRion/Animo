"""The brain in the middle. Around it stand modules, and each one is a way to make a video: a 3D world, a ready-made explanation, a stage where things move.

Every module says for itself how well it fits a question. The brain asks them all, begins with the best one, looks at what it made, and goes on to the next one if
that is no good. What it did and why is written down, so one can see it later.

The program ranks the modules and not the AI, because a small AI is good at filling in a form and bad at judging: it called 12 of 19 bad videos good, and when two
ready-made explanations were only offered to it, it never chose one. But it has a veto: each module lets it say "this does not show the answer".

A new way to make videos is one more class in ``MODULES``. Nothing else has to know about it.
"""

from __future__ import annotations

import http.client
import time
import traceback
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from . import mechanism, worldplan, worlds
from .planner import Storyboard
from .process import Cancel

if TYPE_CHECKING:
    from .team import Team


@dataclass
class Question:
    """What the user wants, and everything a module may need to know about it."""

    prompt: str
    shape: str = "16:9"
    seconds: int = 20
    seed: int = 0
    pictures: list[dict] | None = None  # the user's own
    extra: str = ""  # more instructions for the AI
    ask_again: bool = True  # a whole new idea is wanted, and not one more try with exact instructions
    avoid: str = ""  # the module that made the first idea, if a second one is wanted that is really different
    cancel: Cancel | None = None
    on_step: Callable[[str], None] = lambda text: None
    stage: Callable[[], Storyboard | None] = lambda: None  # the module that can show anything, set by the team

    @property
    def is_open(self) -> bool:
        """The user left the picture to us: no exact instructions, and no photos that have to be in it."""
        return self.ask_again and not self.extra and not self.pictures


class Module:
    name = ""
    needs_time = 1  # how much work it is for the AI: 1 is little, 3 is much. It decides between two that fit equally well

    def fits(self, question: Question, team: Team) -> int:
        """From 0, not at all, to 10, made for it. This has to be quick, so no AI is asked."""
        raise NotImplementedError

    def make(self, question: Question, team: Team) -> Storyboard | None:
        """The plan of a video, or None if it cannot show the answer after all."""
        raise NotImplementedError


class World(Module):
    """A 3D world, drawn by the graphics chip."""

    name = "3D world"

    def fits(self, question, team):
        if not question.is_open or team.free or team.flat or worldplan.closest(question.prompt) is None:
            return 0
        return 9 if worlds.works() else 0

    def make(self, question, team):
        world = worldplan.closest(question.prompt)
        wish = f"\nThese have to be in it: {', '.join(team.must)}." if team.must else ""
        return worldplan.plan(team.model_for("thinker", worldplan.start(world)), world, question.prompt, question.seed, question.cancel, wish + team.level, host=team.whom not in ("student", "adult"))


class Explanation(Module):
    """One of the eight ready-made ways to explain "how" and "why"."""

    name = "ready-made explanation"

    def fits(self, question, team):
        return 7 if question.is_open and not team.free and mechanism.may_fit(question.prompt) else 0

    def make(self, question, team):
        wish = f"\nThese have to be in the picture: {', '.join(team.must)}." if team.must else ""
        liked = team.learned.example(question.prompt, form=True) if team.learned else []
        for number in range(2 if team.must else 1):
            made = mechanism.plan(team.model_for("thinker", mechanism.START), question.prompt, question.seed + 5 * number, question.cancel, extra=wish + team.level, liked=liked)
            if made and not team.missed(made):
                return made
        return None


class Stage(Module):
    """Drawings, characters, charts and formulas on a stage. It can show anything, so it is always there."""

    name = "stage"
    needs_time = 3

    def fits(self, question, team):
        return 3

    def make(self, question, team):
        return question.stage()


MODULES: tuple[Module, ...] = (World(), Explanation(), Stage())


@dataclass
class Decision:
    """What the brain did for one question."""

    asked: dict[str, int] = field(default_factory=dict)  # how well each module says that it fits
    tried: list[dict] = field(default_factory=list)  # one after the other, and what came of it
    chosen: str = ""


def rank(question: Question, team: Team) -> list[tuple[int, Module]]:
    marks = [(0 if module.name == question.avoid != Stage.name else module.fits(question, team), module) for module in MODULES]
    return sorted(marks, key=lambda m: (-m[0], m[1].needs_time))


def decide(question: Question, team: Team) -> tuple[Storyboard | None, Decision]:
    """The first plan that is good enough, from the module that fits best."""
    ranked, last = rank(question, team), None
    decision = Decision({module.name: mark for mark, module in ranked})
    for mark, module in ranked:
        if not mark:
            continue
        begin, why = time.monotonic(), "done"
        try:
            made = module.make(question, team)
        except (OSError, RuntimeError, http.client.HTTPException) as error:
            if module is ranked[-1][1] or module.name == Stage.name:  # nobody is left who could do it
                raise
            traceback.print_exc()
            made, why = None, f"it stopped: {str(error)[:120]}"
        if made is None and why == "done":
            why = "it cannot show the answer"
        elif made and module.name != Stage.name and (gone := team.missed(made)):  # the stage has its own check, and there is nobody after it
            last, made, why = made, None, f"without {', '.join(gone)}"
        decision.tried.append({"module": module.name, "result": why, "seconds": round(time.monotonic() - begin, 1)})
        if made:
            decision.chosen = module.name
            return made, decision
    return last, decision


# -- the larger choice: which way of working ------------------------------------------------

def ways(mode: str, tone: str, kind: str, has_team: bool) -> list[str]:
    """What the app tries for a new video, one after the other. What people chose in the message box comes first, and there is always something left that nearly always works."""
    if kind not in ("new", "retry"):
        return ["fast"]
    order = ["free"] if mode == "free" else []
    order += ["cartoon"] if tone == "fun" else []
    order += ["team"] if mode != "fast" else []
    return [*(order if has_team else []), "fast"]


# -- everything around the brain ------------------------------------------------------------

@dataclass(frozen=True)
class Part:
    """One module of the app: what it is good at, what it costs, and where it lives."""

    role: str
    name: str
    good_for: str
    work: str  # "program" costs next to nothing, "AI" costs half a minute or more, "graphics chip" and "processor" cost some seconds
    where: str


PARTS = (
    Part("reader", "Reader", "finds out what is wanted, and asks if an idea is unclear", "AI", "generator/reader.py"),
    Part("reader", "File reader", "texts, tables and numbers from files", "program", "generator/data.py"),
    Part("way", "3D world", "space, blood, the sea, weather and land, particles", "AI", "generator/worldplan.py"),
    Part("way", "Ready-made explanation", "how and why questions about everyday things", "AI", "generator/mechanism.py"),
    Part("way", "Stage", "anything else, charts, formulas, exact wishes", "AI", "generator/planner.py"),
    Part("way", "Free", "unusual ideas that fit no form", "AI", "generator/free.py"),
    Part("way", "Fast", "something simple, as the last resort", "AI", "generator/pipeline.py"),
    Part("writer", "Teacher", "clear sentences, step by step", "AI", "prompts/planner"),
    Part("writer", "World guide", "sentences for a 3D world, with short comments", "AI", "prompts/worlds"),
    Part("writer", "Cartoonist", "a script with characters and jokes", "AI", "generator/cartoon.py"),
    Part("creator", "World painter", "3D worlds with light, water and fire", "graphics chip", "generator/worlds.py"),
    Part("creator", "Cast", "people, animals and birds that move", "program", "clawkit/cast.py"),
    Part("creator", "Drawings", "1,300 everyday things", "program", "clawkit/icons.py"),
    Part("creator", "Diagrams", "charts, graphs, tables, formulas", "program", "clawkit/parts.py"),
    Part("creator", "Artist", "things that nobody has drawn", "AI", "generator/director.py"),
    Part("checker", "Fault finder", "missing things, wrong sums, things that overlap", "program", "worker/inspector.py"),
    Part("checker", "Viewer", "whether a picture shows what the sentence says", "AI", "generator/reviewer.py"),
    Part("sound", "Voice", "reads the sentences", "processor", "generator/voice.py"),
    Part("sound", "Sounds", "rain, engines, small bells", "program", "clawkit/sound.py"),
    Part("memory", "Lessons", "what the user liked and what was wrong", "program", "generator/lessons.py"),
)
