"""Summarise a run: python bench/report.py choose"""

from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent.parent


def load(name: str) -> list[dict]:
    rows = []
    for file in sorted((ROOT / "bench/runs" / name).glob("*/*/*/*/result.json")):
        repeat, prompt, method, model = (file.parents[i].name for i in range(4))
        rows.append({**json.loads(file.read_text("utf-8")), "prompt": prompt, "repeat": repeat, "method": method, "model": model})
    return rows


def main(name: str) -> None:
    groups = defaultdict(list)
    for row in load(name):
        groups[row["model"], row["method"]].append(row)
    print("| Model | Method | Videos | Ran first try | Clean first try | Runs after fixes | Clean after fixes | Median time | Median code tokens |")
    print("|---|---|---|---|---|---|---|---|---|")
    for (model, method), rows in sorted(groups.items()):
        n = len(rows)
        def share(count): return f"{count}/{n} ({count / n:.0%})"
        first = [r["attempts"][0] for r in rows]
        best = [r["attempts"][r["best"]] for r in rows]
        print(f"| {model} | {method} | {n} | {share(sum(a['ok'] for a in first))} | {share(sum(a['cost'] == 0 for a in first))} "
              f"| {share(sum(bool(r['video']) for r in rows))} | {share(sum(a['cost'] == 0 for a in best))} "
              f"| {median(r['total_seconds'] for r in rows):.0f}s | {median(a['tokens'] for a in first):.0f} |")
    print("\nMost common first-try problems")
    for key, rows in sorted(groups.items()):
        kinds = Counter()
        for r in rows:
            a = r["attempts"][0]
            kinds.update({i["kind"] for i in a["issues"]} if a["ok"] else [str(a["error"]).split(": ")[1 if str(a["error"]).startswith("Line") else 0][:40]])
        print(f"- {' / '.join(key)}: " + ", ".join(f"{k} {v}" for k, v in kinds.most_common(7)))


if __name__ == "__main__":
    main(sys.argv[1])
