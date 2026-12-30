"""How the models work together: one plans the stage, one draws what has no drawing yet, one looks at the result."""

from __future__ import annotations

import http.client
import json
import time
import traceback
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path

from clawkit_words import colour_in, is_known

from . import brain, cartoon, data, director, lessons, mechanism, modules, planner, reader, reviewer
from .director import Scene
from .models import MAIN, ModelError
from .pipeline import Attempt, Result, add_voice, run_worker
from .planner import Storyboard
from .process import Cancel
from .room import Room

LEVELS = {  # who it is for, told to the AI right after the question
    "": "", "child": "\nIt is for a small child. Use only short, everyday words, compare everything with things from home or the playground, and leave out numbers and special terms.",
    "student": "\nIt is for a pupil who prepares for a test. Say exactly what causes what, and use the terms that a school book uses.",
    "expert": "\nIt is for an adult who knows the basics. Skip what everybody knows, and say how it works in detail, with the exact terms."}
HELPER = MAIN  # plans and looks. A general model that can also see


_WORDS_ONLY = {"formula", "equation", "number", "numbers", "text", "word", "words", "graph", "chart", "loan", "interest", "energy", "pressure", "space", "idea", "time", "calculation"}


@dataclass
class Team:
    room: Room
    writer: str
    helper: str = HELPER
    on_load: Callable[[bool], None] = lambda begins: None
    thinker: str = ""  # who plans. Without one, the helper does it
    reader: str = ""  # who reads the idea
    builder: str = ""  # who builds the modules of the scene
    learned: lessons.Lessons | None = None  # from what the user liked and did not like
    must: tuple[str, ...] = ()  # what has to be in the picture, because the user missed it in the last video
    whom: str = ""  # who the video is for: a key of LEVELS
    flat: bool = False  # no 3D worlds, because this PC cannot draw them
    decision: brain.Decision | None = None  # which module made the last plan, and why
    free: bool = False  # no ready-made way to explain, because it cannot show what the user wants

    def model_for(self, job: str, start: list[dict]):
        """The model for a step. If it does not fit into the memory right now, the helper is good enough."""
        chosen = getattr(self, job)
        if chosen and chosen != self.helper:
            try:
                return self.room.enter(chosen, instructions=start, on_load=self.on_load, careful=True)
            except (ModelError, OSError, RuntimeError):  # too little memory, a missing file, or it does not start
                traceback.print_exc()
                setattr(self, job, "")
        return self.director(start)

    @property
    def level(self) -> str:
        """What the AI is told about the people the video is for."""
        return LEVELS.get(self.whom, "")

    def planner(self):
        return self.model_for("thinker", planner.START)

    def read(self, prompt: str, answers: list[dict] | None = None, pictures: list[dict] | None = None, cancel: Cancel | None = None) -> reader.Brief | None:
        """The first step: what exactly is wanted, and what is unclear."""
        return reader.read(self.model_for("reader", reader.START), prompt, answers, _describe(pictures), cancel)

    def _in_modules(self, prompt: str, brief: reader.Brief, shape: str, seconds: int, seed: int, extra: str, cancel: Cancel | None, on_step: Callable[[str], None]) -> Storyboard | None:
        """One model writes the scene in modules, another one builds them."""
        scene = modules.plan(self.model_for("thinker", modules.PLAN_START), brief, prompt, shape, seconds, seed, extra, cancel)
        if scene is None:
            return None
        return modules.build(self.model_for("builder", modules.BUILD_START), scene, seed, cancel, lambda number, all_: on_step(f"Building part {number} of {all_}"))

    def director(self, start: list[dict] | None = None):
        """The helper has several jobs, so it brings its eyes along and does not have to be loaded twice. Without ``start`` it needs no long instructions."""
        return self.room.enter(self.helper, eyes=True, instructions=start, on_load=self.on_load)

    def artist(self):
        return self.room.enter(self.writer, eyes=self.writer == self.helper, instructions=director.START, on_load=self.on_load)

    def storyteller(self):
        """Tells the story of a free video in words."""
        return self.model_for("thinker", modules.PLAN_START)

    def coder(self, instructions: list[dict]):
        """Writes the code of a free video. In our test, the main AI did this at least as well as the larger model for drawings, and in less time."""
        return self.director(instructions)

    def _think(self, *question) -> Storyboard | None:
        liked = self.learned.example(question[0], form=False) if self.learned else []
        try:
            question = (*question[:4], question[4] + LEVELS.get(self.whom, ""), *question[5:])
            return planner.plan(self.planner(), *question, liked=liked)
        except (OSError, RuntimeError, http.client.HTTPException):
            if not self.thinker:
                raise
            traceback.print_exc()  # the larger planner stopped in the middle, for example because the memory ran out
            self.thinker = ""
            return planner.plan(self.director(planner.START), *question, liked=liked)

    def cartoon(self, prompt: str, seconds: int, seed: int, pictures: list[dict] | None, cancel: Cancel | None = None, extra: str = "") -> Storyboard | None:
        """The fun way: a script with characters and jokes."""
        photos = tuple(p["name"].lower() for p in pictures or [])
        liked = self.learned.example(prompt, form=False, story=True) if self.learned else []
        return cartoon.plan(self.model_for("thinker", cartoon.START), prompt, seconds, seed, cancel, _describe(pictures) + extra + LEVELS.get(self.whom, ""), photos, liked)

    def missed(self, board: Storyboard) -> list[str]:
        """What the user asked for, and what is still not in the picture."""
        shown = json.dumps([board.form, *board.steps], ensure_ascii=False).lower()
        return [w for w in self.must if w not in shown]

    def plan(self, prompt: str, shape: str, seconds: int, seed: int, pictures: list[dict] | None, cancel: Cancel | None = None, extra: str = "",
             brief: reader.Brief | None = None, on_step: Callable[[str], None] = lambda text: None, tries: int = 3, points: list[str] | None = None, avoid: str = "") -> Storyboard | None:
        """A plan. If the program finds a fault in it, the AI hears about it and plans again, and the plan with the fewest faults wins."""
        photos = {p["name"].lower(): p["use"] for p in pictures or []}

        def look(board: Storyboard) -> list[str]:
            return director.faults(prompt, director.cast(board, photos), lambda w: w.lower() in photos or is_known(w)) + [f"this point is missing: {p}" for p in data.missing(points or [], board)] + [f"there is no {w} in the picture" for w in self.missed(board)]

        def once(seed: int, extra: str) -> Storyboard | None:
            board = self._plan_once(prompt, shape, seconds, seed, pictures, cancel, extra, brief, on_step)
            return board and director.asked_pie(prompt, board)

        def on_stage() -> Storyboard | None:
            best = once(seed, extra)
            wrong = look(best) if best else ["no plan"]
            for number in range(1, tries):
                if not wrong:
                    break
                on_step("Looking for a better plan")
                hint = f"\nAn earlier plan had these faults: {'; '.join(wrong[:4])}. Show something else that everybody knows, and keep every detail of the request." if best else ""
                other = once(seed + 11 * number, extra + hint)
                if other and len(now := look(other)) < len(wrong):
                    best, wrong = other, now
            return best and director.labelled(best)

        self.decision = None
        question = brain.Question(prompt, shape, seconds, seed, pictures, extra, tries > 1, avoid, cancel, on_step, on_stage)
        board, self.decision = brain.decide(question, self)
        return board

    def _plan_once(self, prompt: str, shape: str, seconds: int, seed: int, pictures: list[dict] | None, cancel: Cancel | None, extra: str, brief: reader.Brief | None, on_step: Callable[[str], None]) -> Storyboard | None:
        """One plan. If it says a result that does not follow from its own calculation, it is made once more with the right one."""
        extra = _describe(pictures) + extra

        def think(seed: int, extra: str) -> Storyboard | None:
            # In our tests, the main AI alone made 5 of 15 good videos in one go and none in modules. So modules are for a team of models.
            # The brief did not help it either: it kept 19 of 28 exact details with it, and 24 with only the user's own words.
            made = self._in_modules(prompt, brief, shape, seconds, seed, extra, cancel, on_step) if brief and (self.thinker or self.builder) else None
            return made or self._think(prompt, shape, seconds, seed, extra, cancel)
        board = think(seed, extra)
        if board is None or not (right := director.forgotten_result(board)):
            return board
        right = right.replace("\\times", "×").replace("\\div", "÷")
        again = think(seed + 3, f"{extra}\nCalculate carefully: {right}. The last step says this result.")
        return again if again and not director.forgotten_result(again) else board


def with_answers(prompt: str, answers: list[dict] | None) -> str:
    """The idea in the user's own words, together with what the user answered to our questions."""
    return prompt if not answers else prompt + "\nThe user was asked, and answered:\n" + "\n".join(f'- {a["question"]} {a["answer"]}' for a in answers)


def _describe(pictures: list[dict] | None) -> str:
    """What the planner has to know about the user's pictures. It never sees them."""
    return "" if not pictures else "\nThe user added these pictures. Put them on the stage with \"draw\": " + ", ".join(
        f'"{p["name"]}"' + (" (a person with the head of the user)" if p["use"] == "head" else "") for p in pictures)


def make_video(team: Team, prompt: str, out: Path, shape: str = "16:9", seconds: int = 20, quality: str = "480p", fps: int = 30, seed: int = 0,
               style: str = "night", voice: str = "", sounds: bool = False, pictures: list[dict] | None = None, board: Storyboard | None = None, review: bool = True, brief: reader.Brief | None = None,
               render: bool = True, two: bool = False, cancel: Cancel | None = None, on_step: Callable[[str], None] = lambda text: None,
               on_plan: Callable[[list[str]], None] = lambda lines: None) -> Result:
    """Plan, draw, look, correct once, and make the video. With ``two``, there are two different plans and the better one stays. Raises ValueError if there is no scene that works."""
    started, clock, tests = time.monotonic(), {}, 0
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    files = {p["name"]: str(p["path"]) for p in pictures or []}
    photos = {p["name"].lower(): p["use"] for p in pictures or []}

    def timed(name: str, work: Callable):
        begin = time.monotonic()
        try:
            return work()
        finally:
            clock[name] = round(clock.get(name, 0) + time.monotonic() - begin, 1)

    def check(code: str, stills: bool = False) -> dict:
        nonlocal tests
        tests += 1
        return timed("check", lambda: run_worker({"action": "check", "stills": stills, "code": code, "shape": shape, "seed": seed, "pictures": files, "style": style},
                                                 out / f"test{tests}", 60, cancel))

    def draw_missing(scene: Scene) -> None:
        """First something close from the box of drawings, because that is quick and always looks good. If nothing fits,
        the artist draws one thing, and it only stays if it is recognised. All others become a card with their words."""
        missing = director.wishes(scene.board, lambda w: w.lower() in photos or is_known(w) or w in scene.drawings or w in scene.chosen or w in scene.cards)
        for wish in list(missing):
            on_step("Looking for the right drawings")
            if name := timed("choose", lambda: planner.choose_drawing(team.director(), wish, prompt, cancel)):
                scene.chosen[wish] = " ".join(filter(None, [color if (color := colour_in(wish)) and color not in name else "", name.replace("-", " ")]))
                missing.remove(wish)
        drawable = [w for w in missing if not set(w.lower().split()) & _WORDS_ONLY]
        if drawable and not scene.drawings and team.writer != team.helper:  # the small model cannot draw
            wish = drawable[0]
            on_step(f"Drawing: {wish[:60]}")
            made = timed("draw", lambda: director.draw(team.artist(), wish, "drawing1", prompt, lambda code: check(code, stills=True), seed, cancel))
            if made and made.still and timed("look", lambda: reviewer.recognises(team.director(), made.still, wish, cancel)):
                scene.drawings[wish] = made
                missing.remove(wish)
        for thing in (n for s in scene.board.steps for n in s["new"] if n["draw"] in missing):
            if name := director.named(thing):  # an apple instead of the apple cut in half
                scene.chosen[thing["draw"]] = name
        scene.cards.update(w for w in missing if w not in scene.chosen)

    def stage(board: Storyboard, known: Scene | None = None) -> tuple[Scene, dict]:
        """The plan as a scene that was really tried out."""
        cast, cards = lessons.without(director.cast(board, photos), team.learned.wrong() if team.learned else [])
        scene = Scene(cast, *((dict(known.drawings), dict(known.chosen), known.cards | cards) if known else ({}, {}, cards)), photos)
        draw_missing(scene)
        on_step("Setting the stage")
        return scene, check(scene.code(), stills=True)

    def look(result: dict, playing: Storyboard) -> dict | None:
        on_step("Looking at the pictures")
        verdict = timed("look", lambda: reviewer.review(team.director(), prompt, _stills(result), cancel, [director.motion(s) for s in playing.steps]))
        verdicts.append(verdict)
        return verdict

    def think_again(verdict: dict) -> Storyboard | None:
        """One wrong picture is planned again. If most of them are wrong, the whole idea was, so it is planned from the start."""
        wrong = reviewer.worst(verdict)
        if own_board or (wrong is not None and reviewer.score(verdict) > 0.6 and wrong < len(scene.board.steps)):
            if wrong is None or wrong >= len(scene.board.steps):
                return None
            on_step(f"Improving step {wrong + 1}")
            step = timed("improve", lambda: planner.correct(team.director(planner.START), scene.board, wrong + 1, verdict["pictures"][wrong]["see"],
                                                            verdict["problem"] or "The picture does not show what the caption says.", prompt, shape, seed, cancel))
            return Storyboard(scene.board.title, [step if i == wrong else s for i, s in enumerate(scene.board.steps)], scene.board.facts) if step else None
        on_step("Planning it in another way")
        mistake = verdict["problem"] or verdict["pictures"][wrong or 0]["see"]
        return timed("plan", lambda: team.plan(prompt, shape, seconds, seed + 7, pictures, cancel, extra=f"\nAn earlier plan was not understood. A viewer said: {mistake}", brief=brief, on_step=on_step, tries=1))

    def film(scene: Scene, name: str) -> list[bytes]:
        """A quick film of a scene, as the pictures that the AI compares."""
        made = timed("films", lambda: run_worker({"action": "render", "code": scene.code(), "shape": shape, "quality": "480p", "pictures": files, "style": style, "fps": 30, "seed": seed}, out / name, 600, cancel))
        return reviewer.moments(Path(made["video"])) if made["ok"] and made.get("video") else []

    def second_idea(scene: Scene, result: dict) -> tuple[Scene, dict]:
        """Another plan for the same idea. It has to be clearly better to take the place of the first one."""
        on_step("Planning a second idea")
        first = team.decision
        try:
            other = timed("plan", lambda: team.plan(prompt, shape, seconds, seed + 50, pictures, cancel, brief=brief, on_step=on_step, avoid=first.chosen if first else ""))
            if other is None:
                return scene, result
            rival, played = stage(other, scene)
            if not played["ok"] or rival.code() == scene.code():
                return scene, result
            if result["ok"]:
                on_step("Comparing the two ideas")
                films = film(scene, "film1"), film(rival, "film2")
                if not timed("compare", lambda: reviewer.second_is_better(team.director(), prompt, *films, cancel)):
                    team.decision = first
                    return scene, result
            return rival, played
        except (OSError, RuntimeError, http.client.HTTPException):
            if not result["ok"]:
                raise
            traceback.print_exc()  # the first one is still there
            return scene, result

    verdicts: list[dict | None] = []
    own_board = board is not None  # the user has checked it, so it is never thrown away
    if board is None:
        on_step("Planning the video")
        board = timed("plan", lambda: team.plan(prompt, shape, seconds, seed, pictures, cancel, brief=brief, on_step=on_step))
        if board is None:
            raise ValueError("no plan")
    on_plan(board.lines())
    scene, result = stage(board)
    kept = 1
    if two and not own_board:
        first = scene
        scene, result = second_idea(scene, result)
        if scene is not first:
            kept, board = 2, scene.board
            on_plan(board.lines())
    if not result["ok"]:
        raise ValueError(result["error"])
    verdict = look(result, scene.board) if review and (board.form or {}).get("part") not in ("story", "world") else None  # a joke is not what a teacher looks for
    if verdict and not verdict["good"] and (other := think_again(verdict)):
        better, again = stage(other, scene)
        if again["ok"] and (second := look(again, better.board)) and reviewer.score(second) > reviewer.score(verdict):  # the first idea wins a draw
            scene, result = better, again
            on_plan(scene.board.lines())
    code = scene.code()
    best = Attempt(code, ok=True, issues=result["issues"], duration=result["duration"], said=result["said"])
    video, drawn, note = None, {}, None
    if render:
        speech = []
        if voice:
            on_step("Speaking the text")
            speech, note = add_voice(best.said, voice, out / "speech", cancel)
        on_step("Making the video")
        drawn = timed("render", lambda: run_worker({"action": "render", "code": code, "shape": shape, "quality": quality, "pictures": files, "style": style, "speech": speech, "sounds": sounds,
                                                    "fps": fps, "seed": seed}, out / "render", 600, cancel))
        video = drawn.get("video")
        if drawn.get("no_world") and not own_board:  # it worked before, but not now. So the video is made without 3D
            team.flat = True
            return make_video(team, prompt, out, shape, seconds, quality, fps, seed, style, voice, sounds, pictures, None, review, brief, render, two, cancel, on_step, on_plan)
        if not drawn["ok"]:
            raise ValueError(drawn["error"])
    final = Result("team", team.writer, [best], 0, video, drawn.get("seconds", 0), round(time.monotonic() - started, 1), drawn.get("said", []), drawn.get("duration", 0), note, _as_shown(scene))
    (out / "scene.py").write_text(code, "utf-8")
    (out / "result.json").write_text(json.dumps(final.to_json(), ensure_ascii=False, indent=1), "utf-8")
    (out / "team.json").write_text(json.dumps({"facts": board.facts, "title": board.title, "steps": scene.board.steps, "drawings": [d.wish for d in scene.drawings.values()], "chosen": scene.chosen, "cards": sorted(scene.cards),
                                               "kept": kept, "brain": asdict(team.decision) if team.decision else None, "verdicts": verdicts, "times": clock}, ensure_ascii=False, indent=1), "utf-8")
    return final


def _as_shown(scene: Scene) -> dict:
    """The plan with the drawings that were really used, so a change keeps them and people can say which one was wrong."""
    board = asdict(scene.board)
    for thing in (n for s in board["steps"] for n in s["new"]):
        thing["draw"] = scene.chosen.get(thing["draw"], thing["draw"])
    return board


def _stills(result: dict) -> list[tuple[Path, str]]:
    return [(Path(file), text) for file, text in result.get("stills", [])]
