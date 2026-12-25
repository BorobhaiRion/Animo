"""A spoken voice for the captions. It works without internet and is an extra download of about 130 MB."""

from __future__ import annotations

import json
import shutil
import time
import zipfile
from collections.abc import Callable
from pathlib import Path

from .llm import DATA, ROOT, RUNTIME
from .models import ModelError, fetch
from .process import Cancel, Child

MANIFEST = json.loads((ROOT / "models/voice.json").read_text("utf-8"))
FOLDER = DATA / "voice"
_READY = "ready.json"  # written last, so half a download never counts
VOICES = [  # id, name, language
    ("af_heart", "Heart, woman", "English, American"), ("af_bella", "Bella, woman", "English, American"),
    ("am_michael", "Michael, man", "English, American"), ("am_puck", "Puck, man", "English, American"),
    ("bf_emma", "Emma, woman", "English, British"), ("bm_george", "George, man", "English, British"),
    ("ef_dora", "Dora, woman", "Spanish"), ("em_alex", "Alex, man", "Spanish"), ("ff_siwis", "Siwis, woman", "French"),
    ("hf_alpha", "Alpha, woman", "Hindi"), ("hm_omega", "Omega, man", "Hindi"), ("if_sara", "Sara, woman", "Italian"),
    ("im_nicola", "Nicola, man", "Italian"), ("pf_dora", "Dora, woman", "Portuguese"), ("pm_alex", "Alex, man", "Portuguese"),
]
_KNOWN = {v[0] for v in VOICES}


def _stamp() -> str:
    return json.dumps(sorted(f["sha256"] for f in MANIFEST["files"]))


def is_installed() -> bool:
    ready = FOLDER / _READY
    return ready.exists() and ready.read_text("utf-8") == _stamp()


def overview() -> dict:
    return {"installed": is_installed(), "size": MANIFEST["size"], "voices": [{"id": i, "name": n, "language": g} for i, n, g in VOICES]}


def check(voice: str) -> str:
    """An empty string means no voice."""
    if voice and voice not in _KNOWN:
        raise ValueError("Choose a voice from the list.")
    return voice


def download(on_progress: Callable[[int, int], None], cancel: Cancel) -> None:
    total, done = MANIFEST["size"], 0
    FOLDER.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(FOLDER).free < total * 3:
        raise ModelError("Not enough disk space for the voice. It needs about 400 MB.")
    for item in MANIFEST["files"]:
        target = FOLDER / item["path"]
        if not (target.exists() and target.stat().st_size == item["size"]):
            fetch(item["url"], target, item["size"], item["sha256"], lambda have, before=done: on_progress(before + have, total), cancel)
        done += item["size"]
        on_progress(done, total)
    for item in MANIFEST["files"]:  # a Python package file is an ordinary zip archive
        if folder := item.get("unzip_to"):
            with zipfile.ZipFile(FOLDER / item["path"]) as archive:
                archive.extractall(FOLDER / folder)
    (FOLDER / _READY).write_text(_stamp(), "utf-8")


def speakers(said: list[dict], narrator: str) -> list[str]:
    """A voice for each sentence. People in the video get other voices of the same language."""
    others = [v[0] for v in VOICES if v[2] == next(x[2] for x in VOICES if x[0] == narrator) and v[0] != narrator] or [narrator]
    cast: dict[str, str] = {}
    chosen = []
    for row in said:
        who = row["who"] if row["kind"] == "talk" else None
        if who is not None and who not in cast:
            cast[who] = others[len(cast) % len(others)]
        chosen.append(narrator if who is None else cast[who])
    return chosen


def speech_for(said: list[dict], narrator: str, out: Path, cancel: Cancel | None = None) -> list[dict]:
    """Sound files for all captions and speech bubbles of a scene, in order. Titles are not read aloud."""
    lines = [row for row in said if row["kind"] != "title"]
    if not narrator or not lines:
        return []
    return speak(list(zip([row["text"] for row in lines], speakers(lines, narrator))), out, cancel)


def speak(lines: list[tuple[str, str]], out: Path, cancel: Cancel | None = None, speed: float = 1.0) -> list[dict]:
    """Turn (text, voice) pairs into sound files. Returns [{"file": path, "seconds": length}] in the same order."""
    out.mkdir(parents=True, exist_ok=True)
    job, result, log_file = out / "speech.json", out / "speech-result.json", out / "speech.log"
    result.unlink(missing_ok=True)
    job.write_text(json.dumps({"lines": lines, "speed": speed, "folder": str(FOLDER), "out": str(out)}), "utf-8")
    started = time.monotonic()
    with log_file.open("w", encoding="utf-8") as log, Child(
        [RUNTIME / "python/python.exe", "-I", "-X", "utf8", ROOT / "engine/voice/speak.py", job], log, cwd=out, memory_gb=4, alone=True,
    ) as child:
        while child.poll() is None:
            if cancel:
                cancel.check()
            if time.monotonic() - started > 300:
                raise ModelError("Speaking the text took too long.")
            time.sleep(0.05)
    if not result.exists():
        raise ModelError(f"The voice stopped working. {log_file.read_text('utf-8', 'replace')[-300:]}")
    return json.loads(result.read_text("utf-8"))
