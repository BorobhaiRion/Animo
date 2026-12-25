"""Run one scene in its own process.

    python -m worker.run job.json

Job: {"action": "check" | "render", "code": str, "shape": "16:9", "quality": "480p",
      "fps": 30, "seed": 0, "work_dir": path, "result": path}
The result file always contains {"ok": bool, ...}. The caller enforces the time limit.
"""

from __future__ import annotations

import json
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
        manim.config.frame_rate = 4
        manim.Camera.capture_mobjects = lambda *_, **__: None
    else:
        manim.config.output_file = name

    Path(source_file).write_text(job["code"], "utf-8")
    inspector = Inspector(source_file)
    inspector.install()
    namespace: dict = {"__name__": "claw_scene"}
    exec(compile(job["code"], source_file, "exec"), namespace)  # noqa: S102 - checked by codecheck
    scene = namespace[name]()
    scene.render()
    duration = float(scene.time)
    result = {"ok": True, "scene": name, "duration": round(duration, 2), "issues": inspector.report(duration)}
    result["corrections"] = inspector.corrections
    result["said"] = getattr(scene, "claw_said", [])
    if not checking:
        result["video"] = str(scene.renderer.file_writer.movie_file_path)
        _save_poster(Path(result["video"]))
    return result


def _save_poster(video: Path) -> None:
    """A small still next to the video, for lists. Most of the picture is there after three quarters."""
    import av

    try:
        with av.open(str(video)) as film:
            stream = film.streams.video[0]
            still = next(f for i, f in enumerate(film.decode(stream)) if i >= stream.frames * 3 // 4).to_image()
            still.thumbnail((640, 640))
            still.save(video.with_suffix(".jpg"), quality=82)
    except Exception:  # noqa: BLE001 - a video without a still is still a good video
        traceback.print_exc()


if __name__ == "__main__":
    main(sys.argv[1])
