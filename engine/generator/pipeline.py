"""Prompt in, video out: write, check, repair, keep the best version, render."""

from __future__ import annotations

import compileall
import contextlib
import json
import os
import re
import shutil
import sys
import threading
import time
import uuid
import zlib
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from pathlib import Path

from . import recipes, voice as voices, worlds
from .hints import hint_for
from .llm import DATA, ROOT, RUNTIME, LocalModel
from .mend import mend
from .models import ModelError
from .process import Cancel, Child, is_running
from .texts import correct_numbers

ENGINE = ROOT / "engine"
PROMPTS = ROOT / "prompts"
METHODS = ("kit", "plain", "plan")
# What each problem costs when versions are compared. Anything over 0 triggers a repair.
WEIGHT = {"overlap": 3, "hidden": 3, "off": 3, "boxes": 2, "leak": 2, "tiny": 1, "blank": 4, "static": 6, "short": 3, "long": 1, "stale": 4, "covers": 3, "faint": 4, "struck": 2,
          "words": 3, "topic": 9, "picture": 5, "fact": 5}
_STEPS = ["say", "formula", "text", "bullets", "steps", "cycle", "timeline", "compare", "bars", "pie", "graph",
          "slide", "draw", "move", "orbit", "arrow", "highlight"]
_TEXT, _NUMBER = {"type": "string"}, {"type": "number"}


def _many(item: dict, low: int = 2, high: int = 6) -> dict:
    return {"type": "array", "items": item, "minItems": low, "maxItems": high}


def _plan_schema(steps: list[dict]) -> dict:
    return {"type": "object", "required": ["title", "steps"], "additionalProperties": False,
            "properties": {"title": _TEXT, "steps": {"type": "array", "minItems": 3, "maxItems": 14, "items": {"anyOf": steps}}}}


def _step(do: str, **fields) -> dict:
    return {"type": "object", "required": ["do", *fields], "additionalProperties": False, "properties": {"do": {"const": do}, **fields}}


PLAN_SCHEMA = _plan_schema([{"type": "object", "required": ["do"], "properties": {"do": {"enum": _STEPS}}}])
# For the last resort: only steps that cannot go wrong, with every value they need.
_SAFE = [
    _step("say", text=_TEXT), _step("steps", items=_many(_TEXT, 2, 5)), _step("cycle", items=_many(_TEXT, 3, 6)),
    _step("bullets", items=_many(_TEXT, 2, 5)), _step("formula", latex=_many(_TEXT, 1, 7)),
    _step("compare", left_title=_TEXT, left=_many(_TEXT, 1, 4), right_title=_TEXT, right=_many(_TEXT, 1, 4)),
    _step("timeline", events=_many(_many(_TEXT, 2, 2), 2, 5)),
]
# Charts only if the user gave numbers, because otherwise the model makes them up.
_CHARTS = [_step("bars", labels=_many(_TEXT, 2, 8), values=_many(_NUMBER, 2, 8)), _step("pie", labels=_many(_TEXT, 2, 6), values=_many(_NUMBER, 2, 6))]


def safe_schema(prompt: str) -> dict:
    return _plan_schema(_SAFE + _CHARTS if len(re.findall(r"\d+", prompt)) > 1 else _SAFE)


@dataclass
class Attempt:
    code: str
    ok: bool = False
    error: str | None = None
    issues: list[dict] = field(default_factory=list)
    duration: float = 0
    model_seconds: float = 0
    check_seconds: float = 0
    tokens: int = 0
    simple: bool = False  # made by the last resort
    said: list = field(default_factory=list)  # line and finished text of every caption

    @property
    def cost(self) -> int:
        """0 is perfect. A scene that does not run costs more than any layout problem."""
        return sum(WEIGHT.get(i["kind"], 1) for i in self.issues) if self.ok else 1000


@dataclass
class Result:
    method: str
    model: str
    attempts: list[Attempt]
    best: int
    video: str | None
    render_seconds: float
    total_seconds: float
    said: list = field(default_factory=list)  # every sentence with its start time in the finished video
    duration: float = 0
    note: str | None = None  # something the user should know about a video that did work
    board: dict | None = None  # the plan of the team, so that it can be changed later

    def to_json(self) -> dict:
        data = asdict(self)
        for raw, attempt in zip(data["attempts"], self.attempts):
            raw["cost"] = attempt.cost
        return data


class _Bench:
    """One worker that has already loaded Manim and waits for a job. Loading takes longer than most checks.

    Every worker still does only one job, so scenes can never disturb each other. It is locked into a folder of its own,
    which is thrown away afterwards. See sandbox.py.
    """

    def __init__(self):
        self._lock = threading.Lock()
        self._spare: tuple[Child, Path, object] | None = None
        self._ready = False

    def start(self, program: str = "from worker.run import wait; wait()") -> tuple[Child, Path, object]:
        from .sandbox import SandboxError

        for old in BOXES.glob("*"):  # left behind when the app was closed. A box of a running app may be in use at any moment
            if not is_running(old.name.removeprefix("old-").partition("-")[0]):
                _throw_away(old)
        box = BOXES / f"{os.getpid()}-{uuid.uuid4().hex[:12]}"
        box.mkdir(parents=True)
        out = (box / "worker.log").open("w", encoding="utf-8")
        system = os.environ.get("SystemRoot", "")
        # Only what Python needs. The scene does not learn who the user is, and gets no keys that other programs keep here.
        env = {"SystemRoot": system, "PATH": f"{system}\\System32", "CLAW_RUNTIME": str(RUNTIME.resolve()),
               **dict.fromkeys(("TEMP", "TMP", "USERPROFILE", "LOCALAPPDATA", "APPDATA"), str(box))}
        command = [(RUNTIME / "python/python.exe").resolve(), "-I", "-X", "utf8", "-c",
                   f"import sys; sys.path.insert(0, sys.argv[1]); {program}", ENGINE]
        try:
            if not self._ready:
                _open_the_kit()
                self._ready = True
            return Child(command, out, cwd=box, env=env, memory_gb=4, alone=True, waits=True, locked_in=box).__enter__(), box, out
        except BaseException as error:
            out.close()
            _throw_away(box)
            if isinstance(error, SandboxError):  # never run a scene without the lock
                raise ModelError("Windows could not lock the video maker away from your files, so it was not started. Restart the PC and try again. "
                                 f"If it happens again, please report it on GitHub. ({error})") from error
            raise

    def take(self) -> tuple[Child, Path, object]:
        with self._lock:
            spare, self._spare = self._spare, None
            if spare and spare[0].poll() is None:
                return spare
            if spare:  # it ended while it was waiting
                self.stop(spare)
                _throw_away(spare[1])
            return self.start()

    def prepare(self) -> None:
        """Get the next one ready while the model is writing."""
        with self._lock:
            if self._spare is None:
                with contextlib.suppress(ModelError, OSError):  # the next job tries again and reports it
                    self._spare = self.start()

    @staticmethod
    def stop(worker: tuple[Child, Path, object]) -> None:
        worker[0].__exit__()
        worker[2].close()


_WORLD = re.compile(r"\bworld\(")
BOXES = (DATA / "boxes").resolve()
_bench = _Bench()


def _open_the_kit() -> None:
    """What a scene may read: Python with Manim, the kit, and the drawings. Nothing that belongs to the user."""
    if sys.platform != "win32":
        return
    from .sandbox import may_read

    for part in ("clawkit", "worker"):  # a locked worker cannot store what it has compiled, so it would do it every time
        compileall.compile_dir(ENGINE / part, quiet=2)
    for file in ENGINE.glob("clawkit_*.py"):
        compileall.compile_file(file, quiet=2)
    for folder in (RUNTIME / "python", RUNTIME / "typst-packages", RUNTIME / "assets", ENGINE):
        may_read(folder)


def _throw_away(box: Path) -> None:
    """Windows does not rename a folder that is in use, so this never touches a scene that is still running."""
    gone = box if box.name.startswith("old-") else box.with_name(f"old-{box.name}")
    with contextlib.suppress(OSError):
        if gone != box:
            box.rename(gone)
        shutil.rmtree(gone)


def _own_file(name, box: Path) -> Path | None:
    """The part of a path below the box. The scene wrote this path, so it may only name a real file in there."""
    try:
        inside = Path(str(name)).relative_to(box)
    except ValueError:
        return None
    here = box
    for part in inside.parts:
        here = here / part
        if part == ".." or here.is_symlink() or here.is_junction():
            return None
    return inside if here.is_file() else None


def _bring(name, box: Path, work: Path) -> str | None:
    inside = _own_file(name, box)
    if not inside:
        return None
    (work / inside).parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(box / inside, work / inside)
    return str(work / inside)


def _collect(box: Path, work: Path) -> dict | None:
    """Take the result out of the box, and only the files that a scene is expected to make."""
    for name in ("scene.py", "worker.log"):
        _bring(box / name, box, work)
    if not _own_file(box / "result.json", box):
        return None
    try:
        result = json.loads((box / "result.json").read_text("utf-8"))
        if not isinstance(result["ok"], bool):
            return None
        result["stills"] = [[file, str(text)] for name, text in result.get("stills", []) if (file := _bring(name, box, work))]
    except (ValueError, TypeError, KeyError, RecursionError):
        return None
    if "video" in result:
        poster = Path(str(result["video"])).with_suffix(".jpg")
        result["video"] = _bring(result["video"], box, work) if str(result["video"]).endswith(".mp4") else None
        _bring(poster, box, work)
        if not result["video"]:
            return None
    (work / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), "utf-8")
    return result


def _hand_over(job: dict, box: Path) -> dict:
    """Copies of the pictures and voices that belong to this video. The scene cannot reach the originals."""
    def copy(file: str, name: str) -> str:
        return str(shutil.copyfile(file, box / f"{name}{Path(file).suffix}"))

    pictures = {name: copy(file, f"picture{i}") for i, (name, file) in enumerate((job.get("pictures") or {}).items())}
    speech = [{**s, "file": copy(s["file"], f"voice{i}")} if s.get("file") else s for i, s in enumerate(job.get("speech") or [])]
    world = job.get("world") and {**job["world"], "file": copy(job["world"]["file"], "world"), "spots": job["world"]["spots"] and copy(job["world"]["spots"], "spots")}
    return {**job, "pictures": pictures, "speech": speech, "world": world, "work_dir": str(box), "result": str(box / "result.json")}


def run_worker(job: dict, work: Path, limit: float, cancel: Cancel | None = None) -> dict:
    """Run one job in a separate, locked process. If the scene has a 3D world behind it, that one is filmed first, for exactly the moments of this scene."""
    if job.get("world"):
        return _run_worker(job, work, limit, cancel)
    if not _WORLD.search(job["code"]):
        if job["action"] == "render" and job.get("style", "night") == "night":  # every other video stands in a studio with light and depth
            title = re.search(r"self\.title\((.{0,80})", job["code"])
            colours = list(worlds.STUDIO["looks"])
            job = {**job, "world": worlds.studio(colours[zlib.crc32((title[1] if title else "").encode()) % len(colours)], *worlds.picture_size(job.get("shape", "16:9"), job.get("quality", "480p")), cancel)}
        return _run_worker(job, work, limit, cancel)
    job = {**job, "style": "night"}  # white words can be read in front of every world
    if job["action"] != "render":
        return _run_worker(job, work, limit, cancel)
    started = time.monotonic()
    first = _run_worker({**job, "action": "check", "exact": True, "fps": min(30, job.get("fps", 30))}, work / "moments", limit, cancel)
    if not first["ok"]:
        return first
    wish = first.get("world") or {}
    if wish.get("name") in worlds.WORLDS:
        try:
            made = worlds.draw(wish["name"], wish["moments"], *worlds.picture_size(job.get("shape", "16:9"), job.get("quality", "480p")), job.get("fps", 30), first["duration"] + 1.5, work / "world", cancel)
        except worlds.NoWorld as error:
            return {"ok": False, "error": f"No 3D on this PC: {error}", "no_world": True, "seconds": round(time.monotonic() - started, 1)}
        spots = work / "world/spots.json"
        spots.write_text(json.dumps(made["spots"]), "utf-8")
        job["world"] = {"file": made["file"], "spots": str(spots), "fps": made["fps"]}
    result = _run_worker(job, work, limit, cancel)
    shutil.rmtree(work / "world", ignore_errors=True)  # it is in the video now
    return {**result, "seconds": round(time.monotonic() - started, 1)}


def _run_worker(job: dict, work: Path, limit: float, cancel: Cancel | None = None) -> dict:
    """Run one job in a separate, locked process. Stops it on cancel or when it takes too long."""
    work.mkdir(parents=True, exist_ok=True)
    log_file = work / "worker.log"
    for old in (work / "result.json", log_file):
        old.unlink(missing_ok=True)
    started = time.monotonic()
    worker = _bench.take()
    box = worker[1]
    try:
        (box / "job.json").write_text(json.dumps(_hand_over(job, box)), "utf-8")
        worker[0].tell(str(box / "job.json"))
        while worker[0].poll() is None:
            if cancel:
                cancel.check()
            if time.monotonic() - started > limit:
                return {"ok": False, "error": f"The scene did not finish within {limit:.0f} seconds. Look for an endless loop.", "seconds": limit}
            time.sleep(0.02)
        _bench.stop(worker)
        result = _collect(box, work)
    finally:
        _bench.stop(worker)
        _throw_away(box)
        _bench.prepare()
    if result is None:
        said = log_file.read_text("utf-8", "replace")[-300:] if log_file.exists() else ""
        return {"ok": False, "error": f"The scene crashed: {said}", "seconds": 0}
    return result


def describe_pictures(pictures: list[dict]) -> str:
    """What the model has to know. It never sees the pictures themselves."""
    lines = [f'- "{p["name"]}" is a photo of a head. Use stick_figure("{p["name"]}") to get a person with this head.' if p["use"] == "head"
             else f'- "{p["name"]}" is a picture. Use picture("{p["name"]}").' for p in pictures]
    return "\nThe user added these pictures. Use them in the video:\n" + "\n".join(lines) + "\nThere are no other pictures. Draw everything else with ball(), box() and shapes." if lines else ""


def load_messages(method: str, shape: str, prompt: str = "", people: bool = False) -> list[dict]:
    system = (PROMPTS / method / "system.md").read_text("utf-8")
    if method == "plain":
        w, h = (float(x) for x in shape.split(":"))
        system = system.replace("{width}", f"{8 * w / min(w, h):.1f}").replace("{height}", f"{8 * h / min(w, h):.1f}")
    if method == "free":
        w, h = (float(x) for x in shape.split(":"))
        wide, high = 8 * w / min(w, h), 8 * h / min(w, h)
        title, caption = (1.25, 1.35) if w > h * 1.05 else (2.0, 2.2) if h > w * 1.05 else (1.05, 1.4)  # as in clawkit/layout.py
        for name, value in (("{x}", wide / 2 - 0.5), ("{top}", high / 2 - 0.5 - title), ("{bottom}", -high / 2 + 0.5 + caption)):
            system = system.replace(name, f"{value:.1f}")
    messages = [{"role": "system", "content": system.strip()}]
    if method == "kit" and prompt and (chosen := recipes.closest(prompt, people)):
        for recipe in chosen if people else reversed(chosen):  # the most important one last, right before the user's prompt
            messages += [{"role": "user", "content": f"{recipe.question} ({shape} video, about 20 seconds)"},
                         {"role": "assistant", "content": f"```python\n{recipe.code}```"}]
        return messages
    examples = (PROMPTS / method / "examples.md").read_text("utf-8")
    for block in re.split(r"^USER: ", examples, flags=re.M)[1:]:
        question, answer = block.split("\nASSISTANT:\n", 1)
        messages += [{"role": "user", "content": question.strip()}, {"role": "assistant", "content": answer.strip()}]
    return messages


def plan_lines(text: str) -> list[str]:
    """The numbered plan the model writes first. Only finished lines, so nothing flickers."""
    return [m.group(1).strip() for m in re.finditer(r"^# \d+\. (.+)\n", text, flags=re.M)]


def extract_code(reply: str, method: str) -> str:
    """Python source from the model's reply. Plans are wrapped in a scene that plays them."""
    if method == "plan":
        text = reply[reply.find("{"): reply.rfind("}") + 1]
        plan = json.loads(text)
        return f"from clawkit.plan import PlanScene\n\nclass Video(PlanScene):\n    plan = {plan!r}\n"
    blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)(?:```|\Z)", reply, flags=re.S)
    code = max(blocks, key=len) if blocks else reply
    if "import" not in code:
        code = f"from {'manim' if method == 'plain' else 'clawkit'} import *\n\n{code}"
    return mend(code.strip()) + "\n"


def repair_message(attempt: Attempt, method: str) -> str:
    what = "JSON object" if method == "plan" else "Python code block"
    if not attempt.ok:
        return f"The video does not work:\n{attempt.error}\n{hint_for(attempt.error or '')}\n\nFix the cause. Reply with the complete corrected {what} only."
    lines = []
    for issue in attempt.issues[:6]:
        where = f"line {issue['line']}, " if issue.get("line") and method != "plan" else ""
        lines.append(f"- {where}at {issue['time']}s: {issue['message']}")
    problems = "\n".join(lines)
    return (f"The video runs, but the picture has problems:\n{problems}\n\n"
            f"Fix only these problems and keep everything else. Reply with the complete corrected {what} only.")


def _kind(error: str | None) -> str | None:
    """What went wrong, without the line. Guessing ``.text`` and then ``.content`` is the same mistake twice."""
    if error is None:
        return None
    last = error.strip().splitlines()[-1]
    return re.sub(r"'\w+'", "_", last) if last.startswith("AttributeError") else last


def _missing(code: str, prompt: str, pictures: list[dict]) -> list[dict]:
    """The scene must be about the request and use the pictures the user added."""
    found = [] if recipes.is_about(code, prompt) else [("topic", f"The video is about something else. It must be about this: {prompt}")]
    for p in pictures:
        if not re.search(rf"""["']{re.escape(p["name"])}["']""", code, flags=re.I):
            use = f'stick_figure("{p["name"]}")' if p["use"] == "head" else f'picture("{p["name"]}")'
            found.append(("picture", f'The user added "{p["name"]}", but it is not in the video. Use {use}.'))
    return [{"kind": kind, "message": message, "time": 0, "line": None} for kind, message in found]


def add_voice(said: list[dict], voice: str, out: Path, cancel: Cancel | None = None) -> tuple[list[dict], str | None]:
    """The spoken captions. If the voice fails, the video is made without sound and a note says so."""
    try:
        return voices.speech_for(said, voice, out, cancel), None
    except (ModelError, OSError, ValueError):
        return [], "The voice didn't work this time, so this video has no sound."


def _messages(attempt: Attempt) -> list[str]:
    return sorted(issue["message"] for issue in attempt.issues)


def write_plan(model: LocalModel, prompt: str, shape: str = "16:9", seconds: int = 20, seed: int = 0, pictures: list[dict] | None = None,
               cancel: Cancel | None = None, on_plan: Callable[[list[str]], None] = lambda lines: None) -> list[str]:
    """Only the storyboard, so that people can change it before the video is made."""
    pictures = pictures or []
    messages = load_messages("kit", shape, prompt, people=any(p["use"] == "head" for p in pictures))
    messages.append({"role": "user", "content": f"{prompt} ({shape} video, about {seconds} seconds){describe_pictures(pictures)}\n\n"
                     "First write only the plan: 3 to 5 comment lines like # 1. ... with one idea each. No code yet."})
    reply = model.chat(messages, seed=seed, temperature=0.3, max_tokens=220, cancel=cancel, on_text=lambda text: on_plan(plan_lines(text)))
    return plan_lines(reply.text + "\n")[:6]


def make_video(model: LocalModel, prompt: str, out: Path, method: str = "kit", shape: str = "16:9", seconds: int = 20,
               quality: str = "480p", fps: int = 30, seed: int = 0, repairs: int = 3, render: bool = True,
               previous: str | None = None, change: str | None = None, pictures: list[dict] | None = None, style: str = "night", voice: str = "", sounds: bool = False,
               plan: list[str] | None = None, cancel: Cancel | None = None,
               on_step: Callable[[str], None] = lambda message: None,
               on_plan: Callable[[list[str]], None] = lambda lines: None) -> Result:
    """Make a video from a prompt. With ``previous`` and ``change``, edit an earlier scene instead.

    ``pictures`` are pictures the user added: {"name": "me", "use": "head" or "picture", "path": file}.
    ``plan`` is a storyboard the user has checked, ``voice`` reads the captions aloud, ``style`` sets the colours.
    """
    started = time.monotonic()
    out = out.resolve()  # the worker runs in another folder
    out.mkdir(parents=True, exist_ok=True)
    pictures = pictures or []
    files = {p["name"]: str(p["path"]) for p in pictures}
    base = load_messages(method, shape, prompt, people=any(p["use"] == "head" for p in pictures))
    shown = [m["content"] for m in base if m["role"] == "assistant"]
    base.append({"role": "user", "content": f"{prompt} ({shape} video, about {seconds} seconds){describe_pictures(pictures)}"
                 + ("\n\nUse exactly this plan, with one part of the video for each line:\n" + "\n".join(f"# {i}. {line}" for i, line in enumerate(plan, 1)) if plan else "")})
    if previous and change:
        base += [{"role": "assistant", "content": f"```python\n{previous}```"},
                 {"role": "user", "content": f"Change this: {change}\nKeep everything else the same. Reply with the complete Python code block only."}]
    messages, attempts, fresh = list(base), [], False

    for number in range(repairs + 1):
        on_step("Writing the scene" if number == 0 else f"Fixing problems, round {number}")
        reply = model.chat(messages, seed=seed + number, temperature=0.7 if fresh else 0.3,
                           schema=PLAN_SCHEMA if method == "plan" else None, cancel=cancel,
                           on_text=(lambda text: on_plan(plan_lines(text))) if number == 0 else None)
        try:
            attempt = Attempt(extract_code(reply.text, method))
        except json.JSONDecodeError as error:
            attempt = Attempt(reply.text, error=f"This is not valid JSON: {error}")
        attempt.model_seconds, attempt.tokens = round(reply.seconds, 1), reply.tokens
        if attempt.error is None and recipes.is_copy(attempt.code, shown, prompt):
            attempt.error = f"This is a copy of an example. The video must be about: {prompt}"
        if attempt.error is None:
            on_step("Checking the layout")
            work = out / f"try{number}"
            result = run_worker({"action": "check", "code": attempt.code, "shape": shape, "seed": seed, "pictures": files, "style": style}, work, 60, cancel)
            attempt.ok, attempt.error = result["ok"], result.get("error")
            attempt.issues, attempt.duration = result.get("issues", []), result.get("duration", 0)
            if attempt.ok and result.get("corrections"):  # 40 + 56 = 98 needs no model, only the right number
                fixed = correct_numbers(attempt.code, result["corrections"])
                again = run_worker({"action": "check", "code": fixed, "shape": shape, "seed": seed, "pictures": files, "style": style}, work, 60, cancel)
                if again["ok"] and len(again.get("issues", [])) < len(attempt.issues):
                    attempt.code, attempt.issues, result = fixed, again["issues"], again
            attempt.said = result.get("said", [])
            if attempt.ok and method == "kit" and change is None:
                attempt.issues = attempt.issues + _missing(attempt.code, prompt, pictures)
            attempt.check_seconds = result["seconds"]
        attempts.append(attempt)
        if attempt.cost == 0:
            break
        # Continue from the best version so far, not from a repair that made things worse.
        source = min(attempts, key=lambda a: a.cost)
        same = [a for a in attempts[:-1] if (_kind(a.error), _messages(a)) == (_kind(attempt.error), _messages(attempt))]
        fresh = bool(same) and not fresh
        if fresh:  # the repair changed nothing, so write the scene again from the start
            messages = list(base)
            continue
        answer = source.code if method != "plan" else reply.text
        fenced = answer if method == "plan" else f"```python\n{answer}```"
        messages = [*base, {"role": "assistant", "content": fenced}, {"role": "user", "content": repair_message(source, method)}]

    if method == "kit" and change is None and not any(a.ok for a in attempts):
        # Nothing ran, so ask for a plan that only allows ready-made pictures. That practically always works.
        on_step("Trying a simpler version")
        messages = [*load_messages("plan", shape), {"role": "user", "content": base[-1]["content"]}]
        reply = model.chat(messages, seed=seed, temperature=0.3, schema=safe_schema(prompt), cancel=cancel)
        try:
            attempt = Attempt(extract_code(reply.text, "plan"), simple=True)
        except json.JSONDecodeError as error:  # cut off in the middle
            attempt = Attempt(reply.text, error=f"This is not valid JSON: {error}", simple=True)
        else:
            result = run_worker({"action": "check", "code": attempt.code, "shape": shape, "seed": seed, "style": style}, out / "simple", 60, cancel)
            attempt.said = result.get("said", [])
            attempt.ok, attempt.error = result["ok"], result.get("error")
            attempt.issues, attempt.duration, attempt.check_seconds = result.get("issues", []), result.get("duration", 0), result["seconds"]
        attempt.model_seconds, attempt.tokens = round(reply.seconds, 1), reply.tokens
        attempts.append(attempt)

    best = min(range(len(attempts)), key=lambda i: (attempts[i].cost, i))
    video, render_seconds, result, speech, note = None, 0.0, {}, [], None
    if render and attempts[best].ok:
        if voice:
            on_step("Speaking the text")
            speech, note = add_voice(attempts[best].said, voice, out / "speech", cancel)
        on_step("Making the video")
        result = run_worker({"action": "render", "code": attempts[best].code, "shape": shape, "quality": quality, "pictures": files, "style": style, "speech": speech, "sounds": sounds,
                             "fps": fps, "seed": seed}, out / "render", 600, cancel)
        render_seconds = result["seconds"]
        video = result.get("video")
        if not result["ok"]:
            attempts[best].error = result["error"]
    final = Result(method, model.id, attempts, best, video, render_seconds, round(time.monotonic() - started, 1),
                   result.get("said", []), result.get("duration", 0), note)
    (out / "scene.py").write_text(attempts[best].code, "utf-8")
    (out / "result.json").write_text(json.dumps(final.to_json(), ensure_ascii=False, indent=1), "utf-8")
    return final
