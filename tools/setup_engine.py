"""Download and unpack the pinned engine and models into .runtime/.

Every file is checked against the SHA-256 in engine/engine.lock.json or
models/registry.json. Interrupted downloads resume.

    python tools/setup_engine.py engine
    python tools/setup_engine.py model januscoder-8b
"""

from __future__ import annotations

import hashlib
import json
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


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        while block := f.read(CHUNK):
            digest.update(block)
    return digest.hexdigest()


def download(url: str, target: Path, size: int, checksum: str) -> None:
    if target.exists() and target.stat().st_size == size and sha256(target) == checksum:
        print(f"ok      {target.name}", flush=True)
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
                            print(f"{done / size:6.1%}  {target.name}", flush=True)
            failures = 0
        except (urllib.error.URLError, TimeoutError, ConnectionError) as error:
            failures += 1
            if failures > 8:
                raise
            print(f"retry   {target.name}: {error}", flush=True)
            time.sleep(min(2**failures, 60))
    actual = sha256(part)
    if actual != checksum:
        part.unlink()
        raise SystemExit(f"Checksum mismatch for {target.name}: got {actual}")
    part.replace(target)
    print(f"ok      {target.name}", flush=True)


def setup_engine() -> None:
    lock = json.loads((ROOT / "engine/engine.lock.json").read_text("utf-8"))
    for item in lock["components"].values():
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
    # srt is pure Python and is only published as source. Nothing else may be compiled.
    subprocess.run(
        [python, "-m", "pip", "install", "--only-binary=:all:", "--no-binary=srt", "--disable-pip-version-check",
         "--no-warn-script-location", *lock["python_packages"], "pytest"],
        check=True,
    )
    print("engine ready", flush=True)


def setup_model(model_id: str) -> None:
    registry = json.loads((ROOT / "models/registry.json").read_text("utf-8"))
    model = next((m for m in registry["models"] if m["id"] == model_id), None)
    if model is None:
        raise SystemExit(f"Unknown model: {model_id}")
    url = f"https://huggingface.co/{model['repo']}/resolve/{model['revision']}/{model['file']}"
    download(url, RUNTIME / "models" / model["file"], model["size"], model["sha256"])


if __name__ == "__main__":
    match sys.argv[1:]:
        case ["engine"]:
            setup_engine()
        case ["model", model_id]:
            setup_model(model_id)
        case _:
            raise SystemExit(__doc__)
