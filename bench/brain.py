"""How often the brain begins with the right module, and how long it thinks. No AI is asked, so this takes a second.

    .runtime\\python\\python.exe bench\\brain.py [exam]
"""

import json
import sys
import time
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine"))
from generator import brain, worldplan, worlds  # noqa: E402

worlds.works = lambda: True
TEAM = SimpleNamespace(free=False, flat=False, must=(), whom="", learned=None)


def choice(prompt: str) -> str:
    first = brain.rank(brain.Question(prompt), TEAM)[0][1].name
    return {"3D world": worldplan.closest(prompt), "ready-made explanation": "way", "stage": "stage"}[first]


questions = json.loads((ROOT / "bench/brain.json").read_text("utf-8"))[sys.argv[1] if len(sys.argv) > 1 else "practice"]
start = time.perf_counter()
found = {q: choice(q) for q in questions}
took = (time.perf_counter() - start) / len(questions) * 1000
wrong = [(q, right, found[q]) for q, right in questions.items() if found[q] != right]
false = sum(right in ("way", "stage") and found[q] not in ("way", "stage") for q, right in questions.items())
print(f"Right: {len(questions) - len(wrong)} of {len(questions)}. A 3D world where none belongs: {false}. {took:.2f} ms for each question.")
for q, right, got in wrong:
    print(f"  {q}  should be {right}, was {got}")
