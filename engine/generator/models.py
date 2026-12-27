"""Which models exist, which suit this PC, and downloading them."""

from __future__ import annotations

import ctypes
import hashlib
import json
import os
import re
import shutil
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path

from .llm import DATA, REGISTRY
from .process import Cancel

OWN = DATA / "own-models.json"
FOLDER = DATA / "models"
HOST = os.environ.get("CLAW_MODEL_HOST") or "https://huggingface.co"  # tests use a local copy. Checksums are verified either way
_AGENT = {"User-Agent": "manim-claw"}


MAIN = "qwen3.5-4b"  # can do every step. The app needs at least this one
JOBS = ("read", "plan", "build", "check", "draw")  # the steps from an idea to a video. Each can have its own model
LEVELS = ("light", "standard", "strong", "workstation")  # how much of a PC a model needs


class ModelError(ValueError):
    """Something about a model that the user can understand and act on."""


def _read(path: Path) -> list[dict]:
    return json.loads(path.read_text("utf-8"))["models"] if path.exists() else []


def all_models() -> list[dict]:
    return _read(REGISTRY) + _read(OWN)


def find(model_id: str) -> dict:
    try:
        return next(m for m in all_models() if m["id"] == model_id)
    except StopIteration:
        raise ModelError("That model is not in the list.") from None


def memory_gb(free: bool = False) -> float:
    """The memory of this PC, or what is free right now."""
    class Status(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong), *((n, ctypes.c_ulonglong) for n in
                    ("total", "free", "total_page", "free_page", "total_virtual", "free_virtual", "extended"))]

    status = Status(length=ctypes.sizeof(Status))
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
    return (status.free if free else status.total) / 2**30


def _files(model: dict) -> list[dict]:
    """A model that can see has a second file for that. Very large ones come in parts."""
    return [model, *model.get("more", []), *([model["eyes"]] if "eyes" in model else [])]


def jobs(model: dict) -> list[str]:
    """The steps that a model can do. An own model is not known, so it may try everything except looking at pictures."""
    return model.get("jobs") or [j for j in JOBS if j != "check"]


def level(model: dict) -> str:
    return model.get("level") or next((name for name, most in zip(LEVELS, (12, 16, 48)) if model["min_ram_gb"] <= most), LEVELS[-1])


def role(model: dict) -> str:
    """What a model can do alone: "main" does every step, "artist" also writes code, "planner" cannot make a video without another one."""
    return model.get("role") or ("artist" if "draw" in jobs(model) else "planner")


def full_size(model: dict) -> int:
    return sum(f["size"] for f in _files(model))


def _have(model: dict) -> int:
    """How much is already here, also from a download that was stopped."""
    total = 0
    for f in _files(model):
        whole, part = FOLDER / f["file"], FOLDER / (f["file"] + ".part")
        total += f["size"] if whole.exists() else part.stat().st_size if part.exists() else 0
    return total


def is_installed(model: dict) -> bool:
    return all((path := FOLDER / f["file"]).exists() and path.stat().st_size == f["size"] for f in _files(model))


def overview() -> list[dict]:
    """The list for the app. At most one is recommended: the one to download next. First the main AI, then the best addition that fits this PC."""
    memory = memory_gb() + 0.6  # a "16 GB" PC reports a little less
    rows = [{**{k: m[k] for k in ("id", "name", "license", "min_ram_gb")}, "size": full_size(m), "summary": m.get("summary", ""), "role": role(m), "level": level(m), "jobs": jobs(m), "tested": m.get("tested", False),
             "own": m.get("own", False), "installed": (there := is_installed(m)), "have": 0 if there else _have(m), "fits": m["min_ram_gb"] <= memory} for m in all_models()]
    good = {MAIN, *(m["id"] for m in all_models() if m.get("recommended"))}
    following = next((r["id"] for r in rows if r["id"] in good and r["fits"] and not r["installed"]), "")
    for row in rows:
        row["recommended"] = row["id"] == following
    return rows


def add_own(link: str) -> dict:
    """Add a GGUF model from a Hugging Face file link. Nothing is downloaded yet."""
    match = re.fullmatch(r"https://huggingface\.co/([\w.-]+/[\w.-]+)/(?:blob|resolve)/([\w.-]+)/([\w./-]+\.gguf)(?:\?.*)?", link.strip())
    if not match:
        raise ModelError("Paste the link of a .gguf file on huggingface.co.")
    repo, _, file = match.groups()
    try:
        with urllib.request.urlopen(urllib.request.Request(f"https://huggingface.co/api/models/{repo}?blobs=true", headers=_AGENT), timeout=20) as r:
            data = json.load(r)
    except (urllib.error.URLError, TimeoutError):
        raise ModelError("Could not reach that model. Check the link and your internet connection.") from None
    entry = next((s for s in data.get("siblings", []) if s["rfilename"] == file and s.get("lfs")), None)
    if data.get("gated") or entry is None:
        raise ModelError("That file is not publicly available.")
    if re.search(r"-0000\d-of-", file):
        raise ModelError("Models split into several files are not supported yet. Choose a single file.")
    size = entry["size"]
    name = Path(file).stem
    model = {"id": "own-" + re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-"), "name": name, "own": True, "summary": "Added by you. Not tested with Manim-Claw.",
             "license": (data.get("cardData") or {}).get("license", "unknown"), "repo": repo, "revision": data["sha"], "file": Path(file).name,
             "path": file, "size": size, "sha256": entry["lfs"]["sha256"], "min_ram_gb": max(8, round(size / 2**30 * 1.4 + 5)), "context": 12288}
    models = [m for m in _read(OWN) if m["id"] != model["id"]] + [model]
    OWN.write_text(json.dumps({"schema": 1, "models": models}, indent=1), "utf-8")
    return model


def fetch(url: str, target: Path, size: int, checksum: str, on_progress: Callable[[int], None], cancel: Cancel) -> None:
    """Download one file with resume, then verify it. A stopped download continues next time."""
    part = target.with_name(target.name + ".part")
    target.parent.mkdir(parents=True, exist_ok=True)
    have = part.stat().st_size if part.exists() else 0
    failures = 0
    while have < size:
        cancel.check()
        try:
            request = urllib.request.Request(url, headers={**_AGENT, "Range": f"bytes={have}-"})
            with urllib.request.urlopen(request, timeout=30) as response, part.open("ab" if response.status == 206 else "wb") as f:
                have = have if response.status == 206 else 0
                while block := response.read(1 << 19):
                    f.write(block)
                    have += len(block)
                    on_progress(have)
                    cancel.check()
            failures = 0
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            failures += 1
            if failures > 5:
                raise ModelError("The download keeps stopping. Check your internet connection and try again. It will continue where it stopped.") from None
    digest = hashlib.sha256()
    with part.open("rb") as f:
        while block := f.read(1 << 22):
            digest.update(block)
            cancel.check()
    if digest.hexdigest() != checksum:
        part.unlink()
        raise ModelError("The downloaded file is damaged. Please download it again.")
    part.replace(target)


def download(model_id: str, on_progress: Callable[[int, int], None], cancel: Cancel) -> None:
    model = find(model_id)
    total = full_size(model)
    FOLDER.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(FOLDER).free < total - _have(model) + 2 * 2**30:
        raise ModelError(f"Not enough disk space. This needs {total / 1e9:.1f} GB plus 2 GB spare.")
    done = 0
    for f in _files(model):
        target = FOLDER / f["file"]
        if not (target.exists() and target.stat().st_size == f["size"]):
            url = f"{HOST}/{model['repo']}/resolve/{model['revision']}/{f.get('path', f['file'])}"
            fetch(url, target, f["size"], f["sha256"], lambda have, before=done: on_progress(before + have, total), cancel)
        done += f["size"]
        on_progress(done, total)
