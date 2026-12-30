"""Run one scene in its own process.

    python -m worker.run job.json

Job: {"action": "check" | "render", "code": str, "shape": "16:9", "quality": "480p",
      "fps": 30, "seed": 0, "work_dir": path, "result": path}
With "stills": true, a check also draws one picture for each caption.
The result file always contains {"ok": bool, ...}. The caller enforces the time limit.
"""

from __future__ import annotations

import contextlib
import json
import os
import sys
import time
import traceback
from pathlib import Path


def _describe(error: BaseException, source_file: str) -> dict:
    """An error message a model can act on: the last line of its own code, and why."""
    line = None
    for frame in traceback.extract_tb(error.__traceback__):
        if frame.filename == source_file:
            line = frame.lineno
    text = " ".join(str(error).split())[:400]
    where = ""
    if line:
        source = Path(source_file).read_text("utf-8").splitlines()[line - 1].strip()
        where = f"Line {line}: {source[:120]}\n"
    return {"ok": False, "error": f"{where}{type(error).__name__}: {text}", "line": line}


def main(job_path: str) -> None:
    started = time.monotonic()
    job = json.loads(Path(job_path).read_text("utf-8"))
    work = Path(job["work_dir"])
    work.mkdir(parents=True, exist_ok=True)
    source_file = str(work / "scene.py")
    result: dict
    try:
        from worker.codecheck import CodeProblem, scene_class

        try:
            name = scene_class(job["code"])
        except CodeProblem as error:
            result = {"ok": False, "error": str(error), "line": None}
        else:
            result = _run(job, work, source_file, name)
    except BaseException as error:  # noqa: BLE001 - the parent needs every failure as data
        result = _describe(error, source_file)
    result["seconds"] = round(time.monotonic() - started, 2)
    Path(job["result"]).write_text(json.dumps(result, ensure_ascii=False, indent=1), "utf-8")


def wait() -> None:
    """Load everything slow first, then wait for the path of a job. Used to have a worker ready before it is needed."""
    with contextlib.suppress(Exception):  # the job itself reports what is wrong
        import manim  # noqa: F401

        import clawkit  # noqa: F401
        from worker import codecheck, inspector  # noqa: F401
    if job_path := sys.stdin.readline().strip():
        os.chdir(Path(job_path).parent)
        main(job_path)


def _run(job: dict, work: Path, source_file: str, name: str) -> dict:
    import manim
    import numpy as np
    import random

    import clawkit  # installs the offline formula renderer for every scene
    from worker.inspector import Inspector

    checking = job["action"] == "check"
    clawkit.set_shape(job.get("shape", "16:9"), job.get("quality", "480p"), job.get("fps", 30))
    clawkit.use_style(job.get("style") or "night")
    clawkit.pictures.use(job.get("pictures") or {})
    clawkit.known.speech[:] = job.get("speech") or []
    clawkit.known.world = _world(job.get("world"))
    clawkit.known.sounds = bool(job.get("sounds")) and not checking
    manim.Text.set_default(font=clawkit.theme.FONT)
    manim.config.media_dir = str(work / "media")  # never shared: Manim's caches are not safe across processes
    manim.config.verbosity = "ERROR"
    manim.config.progress_bar = "none"
    manim.config.disable_caching = True
    seed = int(job.get("seed", 0))
    random.seed(seed)
    np.random.seed(seed)
    if checking:
        # Same picture size as the real video: Manim cuts text off if the picture is too small.
        # Time is saved by not drawing at all, since only positions are needed.
        manim.config.dry_run = True
        manim.config.frame_rate = job.get("fps", 30) if job.get("exact") else 4  # the moments of a 3D world have to be the same as in the video
        draw = manim.Camera.capture_mobjects
        manim.Camera.capture_mobjects = lambda *_, **__: None
    else:
        manim.config.output_file = name

    Path(source_file).write_text(job["code"], "utf-8")
    inspector = Inspector(source_file)
    inspector.install()
    namespace: dict = {"__name__": "claw_scene"}
    exec(compile(job["code"], source_file, "exec"), namespace)  # noqa: S102 - checked by codecheck
    scene = namespace[name]()
    stills: dict[int, str] = {}
    if checking and job.get("stills"):
        first: list = []  # the screen when the sentence appeared

        def on_moment(number: int) -> None:
            stills[number] = _still([*first, _screen(scene, draw, scene.travels)], work / f"still{number}.jpg")
            first.clear()
            scene.travels = []

        scene.travels = []
        scene.on_moment, scene.on_caption = on_moment, lambda: first.append(_screen(scene, draw))
    scene.render()
    duration = float(scene.time)
    result = {"ok": True, "scene": name, "duration": round(duration, 2), "issues": inspector.report(duration)}
    result["corrections"] = inspector.corrections
    result["said"] = getattr(scene, "claw_said", [])
    if clawkit.known.in_world:
        result["world"] = {"name": clawkit.known.world_name, "moments": [[round(t, 3), look] for t, look in clawkit.known.world_moments]}
    sentences = [s["text"] for s in result["said"] if s["kind"] != "title"]
    result["stills"] = [[stills[i], text] for i, text in enumerate(sentences) if i in stills]
    if not checking:
        result["video"] = str(scene.renderer.file_writer.movie_file_path)
        _start_fast(Path(result["video"]))
        _save_poster(Path(result["video"]))
    return result


def _world(given: dict | None) -> dict | None:
    """The film of a 3D world that was drawn for this scene."""
    if not given:
        return None
    from clawkit.world import Film

    return {"film": Film(given["file"], given["fps"], bool(given.get("still"))), "fps": given["fps"], "spots": json.loads(Path(given["spots"]).read_text("utf-8")) if given.get("spots") else []}


def _screen(scene, draw, more=()):
    """Draw the screen as it is now. A check skips all drawing, so this is the only picture. The words around it are left out:
    a model that can read "This is a bottle" says that it sees a bottle, whatever there really is."""
    from clawkit.layout import regions
    from manim import config
    from PIL import Image

    camera = scene.renderer.camera
    camera.reset()
    view = getattr(camera, "view", None)
    near = (view.centre, view.close) if view is not None else None
    if near:
        view.rest()  # the checker sees the whole picture, however it is filmed
    around = [m for m in (getattr(scene, "_title", None), getattr(scene, "_caption", None)) if m is not None]
    draw(camera, [*(m for m in scene.mobjects if not any(m is a for a in around)), *more])
    if near:
        view.centre, view.close = near
    picture = Image.fromarray(camera.pixel_array).convert("RGB")
    main, scale = regions()["main"], picture.height / config.frame_height
    top, bottom = ((config.frame_height / 2 - y) * scale for y in (main.top + 0.1, main.bottom - 0.1))
    picture = picture.crop((0, max(0, int(top)), picture.width, min(picture.height, int(bottom))))
    picture.thumbnail((640, 640))
    return picture


def _still(screens: list, target: Path) -> str:
    """One picture for a sentence. If things moved meanwhile, it has two halves: before and after."""
    from PIL import Image, ImageChops, ImageStat

    before, after = screens[0], screens[-1]
    if max(ImageStat.Stat(ImageChops.difference(before, after)).mean) < 0.6:
        after.save(target, quality=85)
        return str(target)
    tall = after.height > after.width
    both = Image.new("RGB", (after.width * 2 + 12, after.height) if tall or after.width <= after.height else (after.width, after.height * 2 + 12), "#ffffff")
    both.paste(before, (0, 0))
    both.paste(after, (after.width + 12, 0) if both.width > after.width else (0, after.height + 12))
    both.save(target, quality=85)
    return str(target)


def _start_fast(video: Path) -> None:
    """The list of contents of an MP4 file goes to its beginning. Then a player can start at once, here and on every website. Nothing is drawn again."""
    import av

    quick = video.with_suffix(".quick.mp4")
    try:
        with av.open(str(video)) as film, av.open(str(quick), "w", options={"movflags": "faststart"}) as new:
            streams = {s.index: new.add_stream_from_template(s) for s in film.streams if s.type in ("video", "audio")}
            for packet in film.demux(*(film.streams[i] for i in streams)):
                if packet.size:  # the last one is empty
                    packet.stream = streams[packet.stream.index]
                    new.mux(packet)
        quick.replace(video)
    except Exception:  # noqa: BLE001 - it only starts a little later
        traceback.print_exc()
        quick.unlink(missing_ok=True)


def _save_poster(video: Path) -> None:
    """A small still next to the video, for lists. Most of the picture is there after three quarters."""
    import av

    try:
        with av.open(str(video)) as film:
            stream = film.streams.video[0]
            still = next(f for i, f in enumerate(film.decode(stream)) if i >= stream.frames * 3 // 4).to_image()
            still.thumbnail((1280, 1280))  # as large as the window shows it
            still.save(video.with_suffix(".jpg"), quality=82)
    except Exception:  # noqa: BLE001 - a video without a still is still a good video
        traceback.print_exc()


if __name__ == "__main__":
    main(sys.argv[1])
