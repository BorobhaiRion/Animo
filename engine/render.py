"""Make a video from a code file that the app saved, for people who want to change the code themselves. No AI is involved.

    python engine/render.py "How a rainbow forms.py" --quality 1080p

The scene runs in the same sandbox as every other one.
"""

import argparse
import re
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from generator.pipeline import run_worker  # noqa: E402

HEADER = '''# {title}
#
# Made with Manim-Claw. To make the video again after you changed something, open PowerShell in the folder
# of Manim-Claw and write this, with the place of this file at the end:
#
#     .runtime\\python\\python.exe engine\\render.py --quality 1080p "this file.py"
#
# The code uses Manim and clawkit, the scene kit in the folder engine of Manim-Claw.{pictures}
# shape: {shape}
# style: {style}

'''


def with_header(code: str, title: str, shape: str, style: str, pictures: list[str]) -> str:
    own = "".join(f'\n# It uses your picture "{name}". Add this to the command: --picture "{name}=place of the picture.png"' for name in pictures)
    return HEADER.format(title=" ".join(title.split()), shape=shape, style=style, pictures=own) + code


def setting(code: str, name: str, otherwise: str) -> str:
    found = re.search(rf"^# {name}: (\S+)$", code, re.M)
    return found[1] if found else otherwise


def render(file: Path, quality: str = "720p", fps: int = 30, pictures: dict[str, str] | None = None) -> Path:
    code = file.read_text("utf-8-sig")
    with tempfile.TemporaryDirectory() as work:
        result = run_worker({"action": "render", "code": code, "shape": setting(code, "shape", "16:9"), "style": setting(code, "style", "night"),
                             "quality": quality, "fps": fps, "pictures": pictures or {}}, Path(work), 3600)
        if not result["ok"]:
            raise SystemExit(f"This did not work.\n{result['error']}")
        target, number = file.with_suffix(".mp4"), 2
        while target.exists():  # never replace the video that is there
            target, number = file.with_name(f"{file.stem} ({number}).mp4"), number + 1
        shutil.copyfile(result["video"], target)
    return target


def main() -> None:
    parser = argparse.ArgumentParser(description="Make a video from a code file that the app saved.")
    parser.add_argument("file", type=Path)
    parser.add_argument("--quality", choices=["480p", "720p", "1080p", "1440p", "4k"], default="720p")
    parser.add_argument("--fps", type=int, choices=[30, 60], default=30)
    parser.add_argument("--picture", action="append", default=[], metavar="NAME=FILE", help="one of your own pictures (PNG) that the code uses")
    a = parser.parse_args()
    sys.stdout.reconfigure(errors="replace")  # an old console cannot show every letter of a folder
    if not a.file.is_file():
        parser.error(f"There is no file {a.file}.")
    print(f"Done: {render(a.file, a.quality, a.fps, dict(p.split('=', 1) for p in a.picture))}")


if __name__ == "__main__":
    main()
