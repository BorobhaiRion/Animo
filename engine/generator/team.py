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

from . import director, planner, reviewer
from .director import Scene
from .models import MAIN, ModelError
from .pipeline import Attempt, Result, add_voice, run_worker
from .planner import Storyboard
from .process import Cancel
from .room import Room

HELPER = MAIN  # plans and looks. A general model that can also see


_WORDS_ONLY = {"formula", "equation", "number", "numbers", "text", "word", "words", "graph", "chart", "loan", "interest", "energy", "pressure", "space", "idea", "time", "calculation"}


@dataclass
class Team:
    room: Room
    writer: str
    helper: str = HELPER
    on_load: Callable[[bool], None] = lambda begins: None
    thinker: str = ""  # a larger model that only plans. Without one, the helper does it

    def planner(self):
        """Who writes the plan. If the larger planner does not fit into the memory right now, the helper is good enough."""
        if self.thinker and self.thinker != self.helper:
            try:
                return self.room.enter(self.thinker, instructions=planner.START, on_load=self.on_load, careful=True)
            except (ModelError, OSError, RuntimeError):  # too little memory, a missing file, or it does not start
                traceback.print_exc()
                self.thinker = ""
        return self.director()

    def director(self):
        """The helper has two jobs, so it brings its eyes along and does not have to be loaded twice."""
        return self.room.enter(self.helper, eyes=True, instructions=planner.START, on_load=self.on_load)

    def artist(self):
        return self.room.enter(self.writer, eyes=self.writer == self.helper, instructions=director.START, on_load=self.on_load)

    def _think(self, *question) -> Storyboard | None:
        try:
            return planner.plan(self.planner(), *question)
        except (OSError, RuntimeError, http.client.HTTPException):
            if not self.thinker:
                raise
            traceback.print_exc()  # the larger planner stopped in the middle, for example because the memory ran out
            self.thinker = ""
            return planner.plan(self.director(), *question)

    def plan(self, prompt: str, shape: str, seconds: int, seed: int, pictures: list[dict] | None, cancel: Cancel | None = None, extra: str = "") -> Storyboard | None:
        """A plan. If it says a result that does not follow from its own calculation, it is made once more with the right one."""
        extra = _describe(pictures) + extra
        board = self._think(prompt, shape, seconds, seed, extra, cancel)
        if board is None or not (right := director.forgotten_result(board)):
            return board
        right = right.replace("\\times", "×").replace("\\div", "÷")
        again = self._think(prompt, shape, seconds, seed + 3, f"{extra}\nCalculate carefully: {right}. The last step says this result.", cancel)
        return again if again and not director.forgotten_result(again) else board


def _describe(pictures: list[dict] | None) -> str:
    """What the planner has to know about the user's pictures. It never sees them."""
    return "" if not pictures else "\nThe user added these pictures. Put them on the stage with \"draw\": " + ", ".join(
        f'"{p["name"]}"' + (" (a person with the head of the user)" if p["use"] == "head" else "") for p in pictures)


def make_video(team: Team, prompt: str, out: Path, shape: str = "16:9", seconds: int = 20, quality: str = "480p", fps: int = 30, seed: int = 0,
               style: str = "night", voice: str = "", pictures: list[dict] | None = None, board: Storyboard | None = None, review: bool = True,
               render: bool = True, cancel: Cancel | None = None, on_step: Callable[[str], None] = lambda text: None,
               on_plan: Callable[[list[str]], None] = lambda lines: None) -> Result:
    """Plan, draw, look, correct once, and make the video. Raises ValueError if there is no scene that works."""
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
        scene = Scene(director.cast(board, photos), *((dict(known.drawings), dict(known.chosen), set(known.cards)) if known else ({}, {}, set())), photos)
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
            step = timed("improve", lambda: planner.correct(team.director(), scene.board, wrong + 1, verdict["pictures"][wrong]["see"],
                                                            verdict["problem"] or "The picture does not show what the caption says.", prompt, shape, seed, cancel))
            return Storyboard(scene.board.title, [step if i == wrong else s for i, s in enumerate(scene.board.steps)], scene.board.facts) if step else None
        on_step("Planning it in another way")
        mistake = verdict["problem"] or verdict["pictures"][wrong or 0]["see"]
        return timed("plan", lambda: team.plan(prompt, shape, seconds, seed + 7, pictures, cancel, extra=f"\nAn earlier plan was not understood. A viewer said: {mistake}"))

    verdicts: list[dict | None] = []
    own_board = board is not None  # the user has checked it, so it is never thrown away
    if board is None:
        on_step("Planning the video")
        board = timed("plan", lambda: team.plan(prompt, shape, seconds, seed, pictures, cancel))
        if board is None:
            raise ValueError("no plan")
    on_plan(board.lines())
    scene, result = stage(board)
    if not result["ok"]:
        raise ValueError(result["error"])
    verdict = look(result, scene.board) if review else None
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
        drawn = timed("render", lambda: run_worker({"action": "render", "code": code, "shape": shape, "quality": quality, "pictures": files, "style": style, "speech": speech,
                                                    "fps": fps, "seed": seed}, out / "render", 600, cancel))
        video = drawn.get("video")
        if not drawn["ok"]:
            raise ValueError(drawn["error"])
    final = Result("team", team.writer, [best], 0, video, drawn.get("seconds", 0), round(time.monotonic() - started, 1), drawn.get("said", []), drawn.get("duration", 0), note, asdict(scene.board))
    (out / "scene.py").write_text(code, "utf-8")
    (out / "result.json").write_text(json.dumps(final.to_json(), ensure_ascii=False, indent=1), "utf-8")
    (out / "team.json").write_text(json.dumps({"facts": board.facts, "title": board.title, "steps": scene.board.steps, "drawings": [d.wish for d in scene.drawings.values()], "chosen": scene.chosen, "cards": sorted(scene.cards),
                                               "verdicts": verdicts, "times": clock}, ensure_ascii=False, indent=1), "utf-8")
    return final


def _stills(result: dict) -> list[tuple[Path, str]]:
    return [(Path(file), text) for file, text in result.get("stills", [])]
