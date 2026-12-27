"""Make one video from the command line.

    python engine/make.py "Explain the Pythagorean theorem" --shape 9:16
"""

import argparse
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from generator import team  # noqa: E402
from generator.llm import ROOT, LocalModel  # noqa: E402
from generator.models import MAIN  # noqa: E402
from generator.pipeline import METHODS, make_video  # noqa: E402
from generator.room import Room  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Turn a prompt into a Manim video.")
    parser.add_argument("prompt")
    parser.add_argument("--model", default=MAIN, help="writes the code, or draws what has no drawing. The main AI always plans and checks")
    for job, what in (("reader", "reads the idea"), ("planner", "plans the scene"), ("builder", "builds its parts")):
        parser.add_argument(f"--{job}", default="", help=f"another model that {what}, such as qwen3.5-9b")
    parser.add_argument("--method", choices=["team", *METHODS], default="team", help="team is Thorough in the app, kit is Fast")
    parser.add_argument("--two", action="store_true", help="make two plans and keep the better one, like Best of two in the app")
    parser.add_argument("--shape", default="16:9", help="video ratio, for example 16:9, 9:16, 1:1 or 3:2")
    parser.add_argument("--quality", choices=["480p", "720p", "1080p", "1440p", "4k"], default="480p")
    parser.add_argument("--fps", type=int, choices=[30, 60], default=30)
    parser.add_argument("--seconds", type=int, default=20)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--gpu", action="store_true", help="use the graphics card for the model")
    parser.add_argument("--out", type=Path)
    a = parser.parse_args()
    sys.stdout.reconfigure(errors="replace")  # an old console cannot show every letter of a folder
    slug = re.sub(r"[^a-z0-9]+", "-", a.prompt.lower()).strip("-")[:40] or "video"
    out = a.out or ROOT / "bench/runs/manual" / slug
    start = time.monotonic()

    def step(message: str) -> None:
        print(f"[{time.monotonic() - start:5.0f}s] {message}", flush=True)

    if a.method == "team":
        room = Room()
        try:
            crew = team.Team(room, a.model, thinker=a.planner, reader=a.reader, builder=a.builder)
            step("Reading the idea")
            brief = crew.read(a.prompt)
            if brief:
                step(f"Understood: {brief.wants}")
                for question in brief.questions:
                    step(f"Unclear, better say it in the prompt: {question['question']} {' / '.join(question['answers'])}")
                brief.questions = []
            result = team.make_video(crew, a.prompt, out, a.shape, a.seconds, a.quality, a.fps, a.seed, brief=brief, two=a.two, on_step=step)
        finally:
            room.empty()
    else:
        step("Loading the model")
        with LocalModel(a.model, a.gpu) as model:
            result = make_video(model, a.prompt, out, a.method, a.shape, a.seconds, a.quality, a.fps, a.seed, on_step=step)
    for i, t in enumerate(result.attempts):
        state = "ok" if t.cost == 0 else t.error or "; ".join(x["message"] for x in t.issues)
        print(f"  try {i}: {t.model_seconds:.0f}s, {t.tokens} tokens, {state}")
    step(f"Done: {result.video}" if result.video else "No working video. Try a simpler prompt.")


if __name__ == "__main__":
    main()
