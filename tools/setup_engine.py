"""Download and unpack the pinned engine and models into .runtime/.

Every file is checked against the SHA-256 in engine/engine.lock.json or
models/registry.json. Interrupted downloads resume.

    python tools/setup_engine.py engine
    python tools/setup_engine.py model qwen3.5-4b

People who use the app never need this: Manim-Claw.cmd calls it on the first start, with --friendly.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNTIME = ROOT / ".runtime"
CHUNK = 1 << 20
show = print  # the first start says things in plain words instead


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        while block := f.read(CHUNK):
            digest.update(block)
    return digest.hexdigest()


def download(url: str, target: Path, size: int, checksum: str) -> None:
    if target.exists() and target.stat().st_size == size and sha256(target) == checksum:
        show(f"ok      {target.name}", flush=True)
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_name(target.name + ".part")
    failures = 0
    while (have := part.stat().st_size if part.exists() else 0) < size:
        request = urllib.request.Request(
            url, headers={"User-Agent": "manim-claw-setup", "Range": f"bytes={have}-"}
        )
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                resumed = response.status == 206
                with part.open("ab" if resumed else "wb") as f:
                    done, last = (have if resumed else 0), time.monotonic()
                    while block := response.read(CHUNK):
                        f.write(block)
                        done += len(block)
                        if time.monotonic() - last > 20:
                            last = time.monotonic()
                            show(f"{done / size:6.1%}  {target.name}", flush=True)
            failures = 0
        except (urllib.error.URLError, TimeoutError, ConnectionError) as error:
            failures += 1
            if failures > 8:
                raise
            show(f"retry   {target.name}: {error}", flush=True)
            time.sleep(min(2**failures, 60))
    actual = sha256(part)
    if actual != checksum:
        part.unlink()
        raise SystemExit(f"Checksum mismatch for {target.name}: got {actual}")
    part.replace(target)
    show(f"ok      {target.name}", flush=True)


def add_microsoft_files(llama: Path, python: Path, windows: Path) -> list[str]:
    """llama.cpp needs three files from Microsoft that a fresh Windows does not have. Python and numpy bring signed copies.
    They are only used if Windows has none, because its own ones are newer. Returns what was added."""
    added = []
    for name in ("msvcp140.dll", "vcruntime140.dll", "vcruntime140_1.dll"):
        if (windows / name).exists() or (llama / name).exists():
            continue
        stem = name.removesuffix(".dll")
        copies = [python / name, *sorted((python / "Lib/site-packages").glob(f"*.libs/{stem}-*.dll"))]
        source = next((c for c in copies if c.exists()), None)
        if source is None:
            raise SystemExit(f"{name} is missing. Install the Microsoft Visual C++ Redistributable.")
        shutil.copyfile(source, llama / name)
        added.append(name)
    return added


def setup_engine(friendly: bool = False) -> None:
    lock = json.loads((ROOT / "engine/engine.lock.json").read_text("utf-8"))
    global show
    say = (lambda text: print(f"  {text}", flush=True)) if friendly else (lambda text: None)
    show = (lambda *_, **__: None) if friendly else print
    say("Step 2 of 3: the program that runs the AI, and the drawings")
    for name, item in lock["components"].items():
        if name == "python" and Path(sys.prefix).resolve() == (RUNTIME / "python").resolve():
            continue  # it is running this
        archive = RUNTIME / "downloads" / item["url"].rsplit("/", 1)[1].replace("%2B", "+")
        download(item["url"], archive, item["size"], item["sha256"])
        target = RUNTIME / item["unpack_to"]
        target.mkdir(parents=True, exist_ok=True)
        if archive.suffix == ".zip":
            with zipfile.ZipFile(archive) as z:
                z.extractall(target)
        else:
            with tarfile.open(archive) as t:
                t.extractall(target, filter="data")
    python = RUNTIME / "python/python.exe"
    say("Step 3 of 3: Manim. This one takes the longest")
    # srt is pure Python and is only published as source. Nothing else may be compiled.
    subprocess.run(
        [python, "-m", "pip", "install", "--only-binary=:all:", "--no-binary=srt", "--disable-pip-version-check",
         "--no-warn-script-location", *(["--quiet"] if friendly else []), *lock["python_packages"], "pytest"],
        check=True,
    )
    add_microsoft_files(RUNTIME / "llama", RUNTIME / "python", Path(os.environ["SystemRoot"]) / "System32")
    for old in RUNTIME.glob("ready-*"):
        old.unlink()
    (RUNTIME / f"ready-{lock['engine_pack']}").write_text("The first start is done. Manim-Claw.cmd looks for this file.\n", "utf-8")
    say("Ready. Manim-Claw opens now.")
    show("engine ready", flush=True)


def setup_model(model_id: str) -> None:
    registry = json.loads((ROOT / "models/registry.json").read_text("utf-8"))
    model = next((m for m in registry["models"] if m["id"] == model_id), None)
    if model is None:
        raise SystemExit(f"Unknown model: {model_id}")
    for f in (model, *([model["eyes"]] if "eyes" in model else [])):  # a model that can see has a second file for that
        url = f"https://huggingface.co/{model['repo']}/resolve/{model['revision']}/{f.get('path', f['file'])}"
        download(url, RUNTIME / "models" / f["file"], f["size"], f["sha256"])


if __name__ == "__main__":
    match sys.argv[1:]:
        case ["engine", *options] if options in ([], ["--friendly"]):
            setup_engine(friendly=bool(options))
        case ["model", model_id]:
            setup_model(model_id)
        case _:
            raise SystemExit(__doc__)
