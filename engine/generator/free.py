"""Free: the AI writes the whole scene as real Manim code. The program tries it out in the locked room, says what is wrong, lets it correct that, and
keeps the best version. Nothing here says what a scene has to look like.

Looking at the pictures and improving the scene after that made none of 12 test videos better and took a minute or two, so it is not done.
"""

from __future__ import annotations

import ast
import contextlib
import json
import re
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from clawkit_words import meant

from . import modules, recipes
from .pipeline import Attempt, Result, add_voice, extract_code, load_messages, repair_message, run_worker
from .process import Cancel
from .reader import Brief

_MATHS = re.compile(r"\b(MathTex|Tex|formula|Axes|NumberPlane|NumberLine|graph|BarChart|bars|pie|Matrix|Polygon|Angle|RightAngle)\(")
_MOVES = re.compile(r"\.animate\b|shift=|LaggedStart|\b(waves|stream|shake|hop|act|grow|paint|fall|fly|Transform\w*|ReplacementTransform|Rotate|Rotating|MoveAlongPath|Indicate|MoveToTarget|GrowArrow|Create|GrowFrom\w+|TracedPath)\(|add_updater")


FUN = "\nTell it as a short, funny cartoon in which the things have faces, feelings and a problem. The facts stay true."


def story(team, prompt: str, brief: Brief | None = None, shape: str = "16:9", seconds: int = 20, seed: int = 0, extra: str = "", cancel: Cancel | None = None) -> modules.Scene | None:
    """What the video tells, sentence by sentence, and what could be seen."""
    count = 3 if seconds <= 10 else 4 if seconds <= 20 else 5  # every sentence is a scene of its own to write, and small models get lost in long code
    return modules.plan(team.storyteller(), brief or Brief(wants=prompt), prompt, shape, seconds, seed, f"{extra}\nUse exactly {count} modules. \"shows\" is one short sentence with at most two new things.", cancel)


def rescue(code: str) -> str:
    """Code that was cut off in the middle, up to the last line that is complete. Other mistakes are left for the AI."""
    lines = code.rstrip().split("\n")
    for keep in range(len(lines), max(len(lines) - 12, 0), -1):
        with contextlib.suppress(SyntaxError):
            ast.parse(short := "\n".join(lines[:keep]) + "\n")
            return short
    return code


def task(prompt: str, scene: modules.Scene | None, pictures: str = "") -> str:
    """The idea and what has to be told. How it is shown is only a suggestion."""
    if scene is None:
        return prompt + pictures
    return f"{prompt}\n" + "\n".join(f'{i}. {m["say"]} | show: {m["shows"]}' for i, m in enumerate(scene.modules, 1)) + pictures


def weak(code: str, said: list[dict], lines: list[str]) -> list[dict]:
    """What a program can see in the code without understanding it: no drawings, sentences without any movement, and sentences that were forgotten."""
    found = []
    if not re.search(r"\b(draw|crowd|icon|stick_figure|picture)\(", code) and not _MATHS.search(code):
        found.append(("picture", 'There is only plain shapes. Use draw("...") for the things that people know, such as draw("dog", height=2).'))
    parts = re.split(r"\bself\.say\(", code)[1:]
    still = [i for i, part in enumerate(parts) if not _MOVES.search(part)]
    if parts and len(still) * 2 >= len(parts) and len(still) > 1:
        names = " and ".join(str(i + 1) for i in still[:3])
        found.append(("static", f"Nothing moves while sentences {names} are read. After each self.say(...), show with a movement what it says."))
    heard = [s["text"] for s in said if s["kind"] == "say"]
    if len(heard) < min(3, len(lines) or 3):
        found.append(("words", f"There are only {len(heard)} sentences. Say all {len(lines) or 3} of them, each with self.say(...)."))
    return [{"kind": kind, "message": message, "time": 0, "line": None} for kind, message in found]


def without(code: str, line: int | None) -> str | None:
    """The code without the one instruction that does not work, or None if others need it. One movement less is better than a minute of waiting."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return None
    wrong = min((n for n in ast.walk(tree) if isinstance(n, ast.Expr) and n.lineno <= (line or 0) <= n.end_lineno), key=lambda n: n.end_lineno - n.lineno, default=None)
    if wrong is None or any(isinstance(n, ast.NamedExpr) for n in ast.walk(wrong)) or re.search(r"\bself\.(say|title)\(", ast.unparse(wrong)):
        return None
    lines = code.split("\n")
    lines[wrong.lineno - 1:wrong.end_lineno] = [" " * wrong.col_offset + "pass"]
    return "\n".join(lines)


def right_words(code: str, around: str) -> str:
    """The plates of the Earth are no dinner plates. Which drawing a word means can be seen from the words around it."""
    return re.sub(r"""\b(draw|crowd)\((["'])([a-zA-Z ]+)\2""", lambda m: f"{m[1]}({m[2]}{meant(m[3], around)}{m[2]}", code)


@dataclass
class _Try:
    attempt: Attempt
    result: dict

    @property
    def rank(self) -> tuple:
        """The smaller the better: it runs, and then the layout."""
        return not self.attempt.ok, self.attempt.cost


def make_video(team, prompt: str, out: Path, shape: str = "16:9", seconds: int = 20, quality: str = "480p", fps: int = 30, seed: int = 0, style: str = "night", voice: str = "",
               sounds: bool = False, pictures: list[dict] | None = None, brief: Brief | None = None, scene: modules.Scene | None = None, extra: str = "", repairs: int = 3, render: bool = True,
               cancel: Cancel | None = None, on_step: Callable[[str], None] = lambda text: None, on_plan: Callable[[list[str]], None] = lambda lines: None) -> Result:
    """Tell the story, write the code, try it, correct it, and film the best version. Raises ValueError if no version works."""
    from .team import _describe

    started, clock, tries = time.monotonic(), {}, []
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    files = {p["name"]: str(p["path"]) for p in pictures or []}

    def timed(name: str, work: Callable):
        begin = time.monotonic()
        try:
            return work()
        finally:
            clock[name] = round(clock.get(name, 0) + time.monotonic() - begin, 1)

    if scene is None:
        on_step("Thinking of a story")
        scene = timed("plan", lambda: story(team, prompt, brief, shape, seconds, seed, extra, cancel))
    lines = scene.lines() if scene else []
    on_plan(lines)
    photos = _describe(pictures).replace('Put them on the stage with "draw"', 'Use them with picture("name", height=2.5)') if pictures else ""
    base = [*load_messages("free", shape), {"role": "user", "content": task(prompt, scene, photos)}]
    shown = [m["content"] for m in base if m["role"] == "assistant"]

    def check(code: str, number: int) -> dict:
        return timed("check", lambda: run_worker({"action": "check", "code": code, "shape": shape, "seed": seed, "pictures": files, "style": style}, out / f"try{number}", 60, cancel))

    def write(messages: list[dict], number: int, heat: float) -> _Try:
        reply = timed("write", lambda: team.coder(base[:-1]).chat(messages, seed=seed + number, temperature=heat, max_tokens=1300, cancel=cancel))
        attempt = Attempt(extract_code(reply.text.rsplit("</think>", 1)[-1], "kit"), model_seconds=round(reply.seconds, 1), tokens=reply.tokens)
        attempt.code = right_words(attempt.code, " ".join([prompt, *lines]))
        if not reply.finished:
            attempt.code = rescue(attempt.code)
        (out / f"scene{number}.py").write_text(attempt.code, "utf-8")
        result: dict = {}
        if recipes.is_copy(attempt.code, shown, prompt):
            attempt.error = f"This is a copy of an example. The video must be about: {prompt}"
        else:
            on_step("Trying it out")
            result = check(attempt.code, number)
            for _ in range(2):
                if result["ok"] or not (shorter := without(attempt.code, result.get("line"))):
                    break
                other = check(shorter, number)
                if not other["ok"] and other.get("line") == result.get("line"):
                    break
                attempt.code, result = shorter, other
            attempt.ok, attempt.error, attempt.said, attempt.duration, attempt.check_seconds = result["ok"], result.get("error"), result.get("said", []), result.get("duration", 0), result["seconds"]
            attempt.issues = result.get("issues", []) + (weak(attempt.code, attempt.said, lines) if attempt.ok else [])
        tries.append(_Try(attempt, result))
        return tries[-1]

    def again(tried: _Try, complaint: str) -> list[dict]:
        return [*base, {"role": "assistant", "content": f"```python\n{tried.attempt.code}```"}, {"role": "user", "content": complaint}]

    on_step("Writing the scene")
    write(base, 0, 0.3)
    fresh = False
    for number in range(1, repairs + 1):
        best = min(tries, key=lambda t: t.rank)
        if best.attempt.ok and (best.attempt.cost <= 2 or best is not tries[-1]):  # good enough, or the last correction did not help
            break
        on_step(f"Correcting the scene, round {number}")
        # The same mistake twice means that a small correction does not help, so it starts anew.
        fresh = len(tries) > 1 and not fresh and tries[-1].attempt.error is not None and tries[-1].attempt.error == tries[-2].attempt.error
        anew = [*base[:-1], {"role": "user", "content": f'{base[-1]["content"]}\n\nAvoid this mistake: {tries[-1].attempt.error}'}]
        write(anew if fresh else again(best, repair_message(best.attempt, "kit")), number, 0.7 if fresh else 0.3)
    best = min(tries, key=lambda t: t.rank)
    if not best.attempt.ok:
        raise ValueError(best.attempt.error or "no scene that works")
    attempt, video, drawn, note = best.attempt, None, {}, None
    if render:
        speech = []
        if voice:
            on_step("Speaking the text")
            speech, note = add_voice(attempt.said, voice, out / "speech", cancel)
        on_step("Making the video")
        drawn = timed("render", lambda: run_worker({"action": "render", "code": attempt.code, "shape": shape, "quality": quality, "pictures": files, "style": style, "speech": speech, "sounds": sounds,
                                                    "fps": fps, "seed": seed}, out / "render", 600, cancel))
        video = drawn.get("video")
        if not drawn["ok"]:
            raise ValueError(drawn["error"])
    attempts = [t.attempt for t in tries]
    final = Result("free", team.helper, attempts, attempts.index(attempt), video, drawn.get("seconds", 0), round(time.monotonic() - started, 1), drawn.get("said", []), drawn.get("duration", 0), note)
    (out / "scene.py").write_text(attempt.code, "utf-8")
    (out / "result.json").write_text(json.dumps(final.to_json(), ensure_ascii=False, indent=1), "utf-8")
    (out / "free.json").write_text(json.dumps({"scene": scene and {"title": scene.title, "picture": scene.picture, "modules": scene.modules}, "times": clock}, ensure_ascii=False, indent=1), "utf-8")
    return final
