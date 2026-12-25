"""Subtitle files from the sentences of a finished video, for YouTube and for people who cannot hear."""

from __future__ import annotations


def _clock(seconds: float) -> str:
    ms = max(0, round(seconds * 1000))
    return f"{ms // 3_600_000:02}:{ms // 60_000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def to_srt(said: list[dict], duration: float) -> str:
    """Every sentence stays until the next one starts, but at most seven seconds."""
    lines = [s for s in said if s["kind"] != "title" and s["text"].strip()]
    blocks = []
    for number, line in enumerate(lines, 1):
        after = lines[number]["start"] if number < len(lines) else duration
        end = max(line["start"] + 0.5, min(after - 0.05, line["start"] + 7))
        blocks.append(f"{number}\n{_clock(line['start'])} --> {_clock(end)}\n{line['text']}\n")
    return "\n".join(blocks)
