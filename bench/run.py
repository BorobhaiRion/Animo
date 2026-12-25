"""Run the test prompts and save every video and measurement. Safe to stop and restart.

    python bench/run.py --name choose --set choose --models januscoder-8b --methods kit plain plan
    python bench/run.py --name full --set full --models januscoder-8b --methods kit --repeats 3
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
METHODS = ("kit", "plain", "plan")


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
    parser.add_argument("--methods", nargs="+", choices=METHODS, default=list(METHODS))
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--repairs", type=int, default=3)
    parser.add_argument("--gpu", action="store_true")
    a = parser.parse_args()

    prompts = json.loads((ROOT / "bench/prompts.json").read_text("utf-8"))["prompts"]
    prompts = [p for p in prompts if (a.set == "full" or p["set"] == a.set) and (not a.only or p["id"] in a.only)]
    folder = ROOT / "bench/runs" / a.name
    frozen_engine(folder)
    from generator.llm import LocalModel
    from generator.pipeline import make_video

    # Prompt first, so a run that is stopped early still compares every method on the same prompts.
    jobs = [(p, method, repeat) for repeat in range(a.repeats) for p in prompts for method in a.methods]
    for model_id in a.models:
        todo = [j for j in jobs if not (folder / f"{model_id}/{j[1]}/{j[0]['id']}/{j[2]}/result.json").exists()]
        print(f"{model_id}: {len(todo)} of {len(jobs)} videos to make", flush=True)
        if not todo:
            continue
        with LocalModel(model_id, a.gpu) as model:
            for number, (p, method, repeat) in enumerate(todo, 1):
                out = folder / model_id / method / p["id"] / str(repeat)
                started = time.monotonic()
                try:
                    r = make_video(model, p["prompt"], out, method, p["shape"], p["seconds"], seed=repeat * 100, repairs=a.repairs)
                    state = f"tries={len(r.attempts)} cost={r.attempts[r.best].cost} video={'yes' if r.video else 'NO'}"
                except Exception:  # noqa: BLE001 - one bad prompt must not end a run of hours
                    out.mkdir(parents=True, exist_ok=True)
                    (out / "crash.txt").write_text(traceback.format_exc(), "utf-8")
                    state = "CRASH, see crash.txt"
                print(f"{number}/{len(todo)} {method:5} {p['id']:24} {time.monotonic() - started:5.0f}s {state}", flush=True)


if __name__ == "__main__":
    main()
