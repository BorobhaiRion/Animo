"""Speech becomes text, with Whisper on this PC. It is an extra download of about 200 MB. No recording is kept."""

from __future__ import annotations

import contextlib
import http.client
import io
import json
import os
import re
import secrets
import shutil
import socket
import threading
import time
import wave
import zipfile
from collections.abc import Callable
from pathlib import Path

import numpy as np

from .llm import DATA, ROOT
from .models import ModelError, fetch
from .process import Cancel, Child

MANIFEST = json.loads((ROOT / "models/listen.json").read_text("utf-8"))
FOLDER = DATA / "listen"
LONGEST = 90  # seconds
RATE = 16000
LANGUAGES = [("en", "English"), ("ar", "Arabic"), ("bn", "Bengali"), ("zh", "Chinese"), ("nl", "Dutch"), ("fr", "French"), ("de", "German"), ("hi", "Hindi"), ("id", "Indonesian"), ("it", "Italian"), ("ja", "Japanese"),
             ("ko", "Korean"), ("pl", "Polish"), ("pt", "Portuguese"), ("ru", "Russian"), ("es", "Spanish"), ("tr", "Turkish"), ("uk", "Ukrainian"), ("ur", "Urdu"), ("vi", "Vietnamese"), ("auto", "Any language, slower")]
_READY = "ready.json"  # written last, so half a download never counts
_NOISE = re.compile(r"\[[^\]]*\]|\([^)]*\)|♪[^♪]*♪?|\*[^*]*\*")  # "[BLANK_AUDIO]" or "(wind blowing)"


def _stamp() -> str:
    return json.dumps(sorted(f["sha256"] for f in MANIFEST["files"]))


def is_installed() -> bool:
    ready = FOLDER / _READY
    return ready.exists() and ready.read_text("utf-8") == _stamp()


def overview() -> dict:
    return {"installed": is_installed(), "size": MANIFEST["size"], "languages": [{"id": i, "name": n} for i, n in LANGUAGES]}


def download(on_progress: Callable[[int, int], None], cancel: Cancel) -> None:
    total, done = MANIFEST["size"], 0
    FOLDER.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(FOLDER).free < total * 2:
        raise ModelError("Not enough disk space for voice input. It needs about 400 MB.")
    for item in MANIFEST["files"]:
        target = FOLDER / item["path"]
        if not (target.exists() and target.stat().st_size == item["size"]):
            fetch(item["url"], target, item["size"], item["sha256"], lambda have, before=done: on_progress(before + have, total), cancel)
        done += item["size"]
        on_progress(done, total)
        if folder := item.get("unzip_to"):
            with zipfile.ZipFile(target) as archive:
                archive.extractall(FOLDER / folder)
    (FOLDER / _READY).write_text(_stamp(), "utf-8")


def samples(recording: bytes) -> np.ndarray:
    """The recording of the window (WebM, MP4 or WAV) as one channel with 16,000 values a second."""
    import av

    pieces, count = [], 0
    try:
        with av.open(io.BytesIO(recording)) as file:
            change = av.AudioResampler(format="s16", layout="mono", rate=RATE)
            for frame in file.decode(audio=0):
                for part in change.resample(frame):
                    pieces.append(part.to_ndarray().reshape(-1))
                    count += len(pieces[-1])
                if count > LONGEST * RATE:
                    break
            pieces += [part.to_ndarray().reshape(-1) for part in change.resample(None)]
    except (av.error.FFmpegError, IndexError, ValueError):
        raise ModelError("The recording can't be read. Try it once more.") from None
    return np.concatenate(pieces)[:LONGEST * RATE] if pieces else np.zeros(0, np.int16)


def _heard(recording: bytes) -> np.ndarray | None:
    """The sound with a short silence around it, without which the first word is often misheard. None if nobody spoke."""
    sound = samples(recording)
    if len(sound) < RATE * 0.3 or np.abs(sound.astype(int)).max() < 200:  # a click by mistake, or a microphone that is switched off
        return None
    quiet = np.zeros(RATE * 3 // 10, np.int16)
    return np.concatenate([quiet, sound, quiet])


def _wav(sound: np.ndarray) -> bytes:
    file = io.BytesIO()
    with wave.open(file, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes(sound.astype("<i2").tobytes())
    return file.getvalue()


def _part(sound: np.ndarray) -> int:
    """How much Whisper looks at, in fiftieths of a second. With too little room at the end, it left out whole sentences."""
    return min(1500, max(300, len(sound) * 50 // RATE * 5 // 4 + 150))


def _clean(text: str) -> str:
    return " ".join(_NOISE.sub(" ", text).split())


class Ear:
    """Whisper stays loaded while somebody speaks, so words can appear at once. It leaves by itself when nobody has spoken for a while."""

    REST = 45  # seconds

    def __init__(self):
        self._lock, self._child, self._log, self._port, self._timer = threading.RLock(), None, None, 0, None
        self._most = ""  # the longest text of the live passes

    def begin(self) -> None:
        """Load it. This takes about a second, in which people begin to speak."""
        with self._lock:
            self._most = ""
            self._load()

    def _load(self) -> None:
        with self._lock:
            self._later()
            if self._child and self._child.poll() is None:
                return
            self.close()
            with socket.socket() as s:
                s.bind(("127.0.0.1", 0))
                self._port = s.getsockname()[1]
            log = DATA / "logs/listen.log"
            log.parent.mkdir(parents=True, exist_ok=True)
            self._log = log.open("w", encoding="utf-8")
            program = next((FOLDER / "program").rglob("whisper-server.exe"))
            self._child = Child([program, "--model", FOLDER / "model.bin", "--host", "127.0.0.1", "--port", self._port, "--threads", max(2, (os.cpu_count() or 4) // 2), "--beam-size", 1, "--best-of", 1],
                                self._log, memory_gb=3, alone=True).__enter__()
            self._later()

    def write(self, recording: bytes, language: str = "en", more: bool = False) -> str:
        """The words so far. At the end, nothing may be missing that was already there: then it listens again and looks at everything."""
        sound = _heard(recording)
        if sound is None:
            return ""
        with self._lock:
            text = self._pass(sound, language, _part(sound))
            if more:
                if len(text.split()) < 0.85 * len(self._most.split()):
                    return self._most  # a pass that lost the beginning. What people already read does not disappear
                self._most = max(self._most, text, key=lambda t: len(t.split()))
                return text
            before, self._most = self._most, ""
            if len(text.split()) < 0.85 * len(before.split()):
                text = max(text, self._pass(sound, language, 1500), key=lambda t: len(t.split()))
            return text

    def _pass(self, sound: np.ndarray, language: str, part: int) -> str:
        with self._lock:
            self._load()
            mark = secrets.token_hex(12)
            fields = {"response_format": "json", "language": language, "audio_ctx": part, "beam_size": 1, "best_of": 1, "temperature": "0.0", "no_timestamps": "true"}
            body = b"".join(f'--{mark}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in fields.items())
            body += f'--{mark}\r\nContent-Disposition: form-data; name="file"; filename="said.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode() + _wav(sound) + f"\r\n--{mark}--\r\n".encode()
            until = time.monotonic() + 20
            while True:
                connection = http.client.HTTPConnection("127.0.0.1", self._port, timeout=60)
                try:
                    connection.request("POST", "/inference", body, {"Content-Type": f"multipart/form-data; boundary={mark}"})
                    answer = connection.getresponse()
                    data = answer.read()
                    if answer.status != 200:
                        raise ModelError("The speech could not be turned into text.")
                    break
                except (ConnectionRefusedError, TimeoutError):  # it is still loading
                    if self._child.poll() is not None or time.monotonic() > until:
                        raise ModelError("Voice input does not start.") from None
                    time.sleep(0.05)
                finally:
                    connection.close()
            self._later()
            return _clean(json.loads(data).get("text", ""))

    def _later(self) -> None:
        if self._timer:
            self._timer.cancel()
        self._timer = threading.Timer(self.REST, self.close)
        self._timer.daemon = True
        self._timer.start()

    def close(self) -> None:
        with self._lock:
            if self._timer:
                self._timer.cancel()
                self._timer = None
            if self._child:
                with contextlib.suppress(OSError):
                    self._child.__exit__()
                self._child = None
            if self._log:
                self._log.close()
                self._log = None


def to_text(recording: bytes, language: str = "en") -> str:
    """What was said. Empty if nobody spoke. Finding out the language takes longer than writing the sentence down, so it is better to know it."""
    sound = _heard(recording)
    if sound is None:
        return ""
    box = DATA / "app/work" / f"listen-{secrets.token_hex(4)}"
    box.mkdir(parents=True)
    try:
        (box / "said.wav").write_bytes(_wav(sound))
        program = next((FOLDER / "program").rglob("whisper-cli.exe"))
        command = [program, "--model", FOLDER / "model.bin", "--file", box / "said.wav", "--language", language, "--threads", max(2, (os.cpu_count() or 4) // 2),
                   # Whisper always looks at 30 seconds (1500 parts), also for a short sentence. This way it only looks at what was said.
                   "--audio-ctx", _part(sound), "--beam-size", 1, "--best-of", 1,
                   "--no-timestamps", "--no-prints", "--output-txt", "--output-file", box / "said"]
        with (box / "log.txt").open("w", encoding="utf-8") as log, Child(command, log, cwd=box, memory_gb=3, alone=True) as child:
            until = time.monotonic() + 120
            while child.poll() is None:
                if time.monotonic() > until:
                    raise ModelError("Listening took too long. Say it in a shorter way, or type it.")
                time.sleep(0.03)
        if not (box / "said.txt").exists():
            raise ModelError("The speech could not be turned into text. Close other programs and try again.")
        return _clean((box / "said.txt").read_text("utf-8", "replace"))
    finally:
        shutil.rmtree(box, ignore_errors=True)
