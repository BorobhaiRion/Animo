"""Run the test prompts and save every video and measurement. Safe to stop and restart.

    python bench/run.py --name choose --set choose --models januscoder-8b --methods kit plain plan
    python bench/run.py --name full --set full --models januscoder-8b --methods kit --repeats 3
    python bench/run.py --name team --set fresh --models januscoder-8b --methods team

"team" is what the app does in Thorough: a planner, an artist and a checker. The model is then the artist. The others use one
model: "kit" is Fast in the app, "plain" is Manim without our kit, and "plan" lets the model fill in a form.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
METHODS = ("team", "kit", "plain", "plan")


def frozen_engine(folder: Path) -> Path:
    """Copy the engine into the run folder and use that copy.

    Results then always belong to one version, even if the code is edited during a long run.
    """
    copy = folder / "engine-version"
    if not copy.exists():
        skip = shutil.ignore_patterns("__pycache__", "tests")
        for part in ("engine", "prompts", "models"):
            shutil.copytree(ROOT / part, copy / part, ignore=skip)
    os.environ["CLAW_RUNTIME"] = str(ROOT / ".runtime")
    sys.path.insert(0, str(copy / "engine"))
    return copy


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--name", required=True, help="folder in bench/runs for the results")
    parser.add_argument("--set", choices=["choose", "full", "fresh"], default="choose", help="first 20 prompts, all, or only the new ones")
    parser.add_argument("--only", nargs="*", help="prompt ids")
    parser.add_argument("--models", nargs="+", required=True)
    parser.add_argument("--methods", nargs="+", choices=METHODS, default=["team", "kit"])
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--repairs", type=int, default=3)
    parser.add_argument("--gpu", action="store_true")
    a = parser.parse_args()

    prompts = json.loads((ROOT / "bench/prompts.json").read_text("utf-8"))["prompts"]
    prompts = [p for p in prompts if (a.set == "full" or p["set"] == a.set) and (not a.only or p["id"] in a.only)]
    folder = ROOT / "bench/runs" / a.name
    frozen_engine(folder)
    from generator.llm import LocalModel
    from generator import team
    from generator.pipeline import make_video
    from generator.room import Room

    # Prompt first, so a run that is stopped early still compares every method on the same prompts.
    jobs = [(p, method, repeat) for repeat in range(a.repeats) for p in prompts for method in a.methods]
    for model_id in a.models:
        todo = [j for j in jobs if not (folder / f"{model_id}/{j[1]}/{j[0]['id']}/{j[2]}/result.json").exists()]
        print(f"{model_id}: {len(todo)} of {len(jobs)} videos to make", flush=True)
        if not todo:
            continue
        room = Room()
        crew = team.Team(room, model_id)
        own = None  # the single model, only loaded when a method needs it. Two models never share the memory
        try:
            for number, (p, method, repeat) in enumerate(sorted(todo, key=lambda job: job[1] != "team"), 1):
                out = folder / model_id / method / p["id"] / str(repeat)
                started = time.monotonic()
                try:
                    if method == "team":
                        r = team.make_video(crew, p["prompt"], out, p["shape"], p["seconds"], seed=repeat * 100)
                    else:
                        if own is None:
                            room.empty()
                            own = LocalModel(model_id, a.gpu).__enter__()
                        r = make_video(own, p["prompt"], out, method, p["shape"], p["seconds"], seed=repeat * 100, repairs=a.repairs)
                    state = f"tries={len(r.attempts)} cost={r.attempts[r.best].cost} video={'yes' if r.video else 'NO'}"
                except Exception:  # noqa: BLE001 - one bad prompt must not end a run of hours
                    out.mkdir(parents=True, exist_ok=True)
                    (out / "crash.txt").write_text(traceback.format_exc(), "utf-8")
                    state = "CRASH, see crash.txt"
                print(f"{number}/{len(todo)} {method:5} {p['id']:24} {time.monotonic() - started:5.0f}s {state}", flush=True)
        finally:
            room.empty()
            if own is not None:
                own.__exit__()


if __name__ == "__main__":
    main()
