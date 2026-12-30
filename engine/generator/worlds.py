"""3D worlds behind the characters and labels. Microsoft Edge, which every Windows has, draws them with the graphics chip.

A scene says which world it wants and at which moment something changes. The program draws exactly these pictures and hands them to the scene as a film.
Edge only gets our own page from ``engine/worlds`` over an address on this PC with a secret in it, and the names of ready-made looks. It never sees what the user wrote.
"""

from __future__ import annotations

import contextlib
import functools
import http.server
import json
import msvcrt
import re
import secrets
import shutil
import subprocess
import threading
import time
import winreg
from pathlib import Path

import av
import numpy as np

from .llm import DATA, ROOT
from .process import Cancel

FOLDER = ROOT / "engine/worlds"
WORLDS = json.loads((FOLDER / "looks.json").read_text("utf-8"))
WORLDS |= {file.stem: json.loads(file.read_text("utf-8")) for file in sorted((FOLDER / "models").glob("*.json"))}  # things built with three.js
STUDIO = json.loads((FOLDER / "studio.json").read_text("utf-8"))  # the background of videos without a world
_PAGES = {"page": ("page.html", "text/html"), "worlds.js": ("worlds.js", "text/javascript"), "spots.js": ("spots.js", "text/javascript")}
_MODULE = re.compile(r"[a-z]+\.js|three/three\.(?:module|core)\.js")
_START, _STILL = 25, 20  # seconds until the first picture, and between two pictures
_STUDIO_VERSION = 4  # a new number draws the studios again
_LARGEST = 1920  # pixels. Larger videos get it scaled up, because one does not see the difference in a soft picture


class NoWorld(RuntimeError):
    """This PC cannot draw it. The video is made in another way."""


def find_browser() -> Path | None:
    for program in ("msedge.exe", "chrome.exe"):
        for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
            with contextlib.suppress(OSError):
                path = Path(winreg.QueryValue(root, rf"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\{program}"))
                if path.exists():
                    return path
    return None


class _Film:
    """Takes the pictures as they come and writes them into a video file."""

    def __init__(self, target: Path, width: int, height: int, fps: int, frames: int):
        self.size, self.frames, self.next, self.problem, self.spots, self.chip = (width, height), frames, 0, "", None, ""
        self.done, self.seen = threading.Event(), time.monotonic()
        self.began = False
        self.box = av.open(str(target), "w")
        self.stream = self.box.add_stream("libx264", rate=fps)
        self.stream.width, self.stream.height, self.stream.pix_fmt = width, height, "yuv420p"
        self.stream.options = {"crf": "13", "preset": "ultrafast", "g": "30"}

    def add(self, number: int, data: bytes) -> None:
        width, height = self.size
        if number != self.next or number >= self.frames or len(data) != width * height * 4:
            raise ValueError("a picture is missing")
        picture = np.frombuffer(data, np.uint8).reshape(height, width, 4)[::-1, :, :3]
        for packet in self.stream.encode(av.VideoFrame.from_ndarray(np.ascontiguousarray(picture), format="rgb24")):
            self.box.mux(packet)
        self.next, self.seen, self.began = number + 1, time.monotonic(), True

    def close(self) -> None:
        with contextlib.suppress(Exception):
            for packet in self.stream.encode(None):
                self.box.mux(packet)
        self.box.close()


def _server(film: _Film, job: dict, secret: str) -> http.server.ThreadingHTTPServer:
    class Handler(http.server.BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *_):
            pass

        def handle_one_request(self):
            with contextlib.suppress(ConnectionError):  # Edge was closed in the middle, which is how it always ends
                super().handle_one_request()
                return
            self.close_connection = True

        def _answer(self, code: int, body: bytes = b"", kind: str = "text/plain") -> None:
            self.send_response(code)
            self.send_header("Content-Type", f"{kind}; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self'; connect-src 'self'")
            self.end_headers()
            self.wfile.write(body)

        def _what(self) -> str | None:
            return self.path[len(secret) + 2:] if self.path.startswith(f"/{secret}/") else None

        def do_GET(self):
            what = self._what()
            if what == "job":
                self._answer(200, json.dumps(job).encode(), "application/json")
            elif what in _PAGES:
                self._answer(200, (FOLDER / _PAGES[what][0]).read_bytes(), _PAGES[what][1])
            elif what and _MODULE.fullmatch(what):
                file = FOLDER / (what if what.startswith("three/") else f"models/{what}")
                self._answer(200, file.read_bytes(), "text/javascript") if file.is_file() else self._answer(404)
            elif what and what.endswith(".glsl") and "/" not in what and "\\" not in what and (FOLDER / what).is_file():
                self._answer(200, (FOLDER / what).read_bytes())
            else:
                self._answer(404)

        def do_POST(self):
            what, size = self._what(), int(self.headers.get("Content-Length") or 0)
            if what is None or size > film.size[0] * film.size[1] * 4 + 8_000_000:
                self.close_connection = True
                return self._answer(404)
            body = self.rfile.read(size)
            try:
                if what.startswith("picture/"):
                    film.add(int(what[8:]), body)
                elif what == "log":
                    film.chip = body.decode("utf-8", "replace")[:200]
                    film.seen = time.monotonic()
                elif what == "failed":
                    raise ValueError(body.decode("utf-8", "replace")[:900])
                elif what == "done":
                    film.spots = json.loads(body)
                    film.done.set()
            except Exception as error:  # noqa: BLE001 - the thread that waits has to hear about it
                film.problem = str(error) or type(error).__name__
                film.done.set()
            self._answer(200)

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def studio(colour: str, width: int, height: int, cancel: Cancel | None = None) -> dict | None:
    """The film of the studio in this colour and size. It is drawn once and then kept. None if this PC cannot draw it."""
    if not works():
        return None
    width, height = size_for(width, height)
    colour = colour if colour in STUDIO["looks"] else "blue"
    place = DATA / "worlds/studio" / f"{colour}-{width}x{height}-{_STUDIO_VERSION}"
    if not (place / "world.mp4").exists():
        part = place.with_name(f"{place.name}.part-{secrets.token_hex(4)}")
        try:
            draw("studio", [(0.0, colour)], width, height, 30, 0.1, part, cancel)
            part.rename(place)
        except (NoWorld, OSError) as error:  # it is only the background
            print(f"No studio: {error}")
            shutil.rmtree(part, ignore_errors=True)
            if not (place / "world.mp4").exists():
                return None
    return {"file": str(place / "world.mp4"), "spots": None, "fps": 30, "still": True}


def size_for(width: int, height: int) -> tuple[int, int]:
    scale = min(1.0, _LARGEST / max(width, height))
    return tuple(max(2, round(x * scale / 2) * 2) for x in (width, height))


def draw(world: str, moments: list[tuple[float, str]], width: int, height: int, fps: int, seconds: float, folder: Path, cancel: Cancel | None = None) -> dict:
    """The film of a world and the place of each thing in every picture: ``{"file", "spots", "fps"}``. Raises NoWorld if this PC cannot draw it."""
    browser = find_browser()
    if browser is None:
        raise NoWorld("There is no Edge and no Chrome on this PC.")
    width, height, fps = *size_for(width, height), min(fps, 30)  # a background does not need more
    folder.mkdir(parents=True, exist_ok=True)
    target, secret = folder / "world.mp4", secrets.token_urlsafe(24)
    frames = max(2, round(seconds * fps))
    what = STUDIO if world == "studio" else WORLDS[world]
    known = what["looks"]
    moments = [(round(float(t), 3), look) for t, look in moments if look in known] or [(0.0, next(iter(known)))]
    job = {"world": what, "moments": moments, "width": width, "height": height, "fps": fps, "frames": frames}
    film = _Film(target, width, height, fps, frames)
    server, program = _server(film, job, secret), None
    profile, held = _own_folder()
    film.seen = time.monotonic()
    try:
        program = subprocess.Popen([str(browser), "--headless=new", f"--user-data-dir={profile}", "--no-first-run", "--no-default-browser-check", "--disable-extensions", "--disable-sync", "--disable-background-networking",
                                    "--disable-component-update", "--disable-domain-reliability", "--no-pings", "--mute-audio", "--ignore-gpu-blocklist", "--enable-unsafe-swiftshader", "--disable-features=Translate,msEdgeStartupBoost",
                                    f"http://127.0.0.1:{server.server_port}/{secret}/page"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        while not film.done.wait(0.1):
            if cancel:
                cancel.check()
            if time.monotonic() - film.seen > (_STILL if film.began else _START):
                raise NoWorld("The 3D pictures did not come.")
        if film.problem:
            raise NoWorld(film.problem)
        film.close()
        return {"file": str(target), "spots": film.spots, "fps": fps, "chip": film.chip}
    finally:
        if program:
            subprocess.run(["taskkill", "/PID", str(program.pid), "/T", "/F"], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW, check=False)
        server.shutdown()
        server.server_close()
        film.close()
        held.close()  # which also lets go of the folder


def _own_folder() -> tuple[Path, object]:
    """Edge keeps its own folder, so it remembers how to draw the worlds, which saves ten seconds. Two at the same time need two of them."""
    place = DATA / "worlds"
    place.mkdir(parents=True, exist_ok=True)
    while True:
        for number in range(3):
            held = (place / f"edge{number}.lock").open("a+b")
            try:
                held.seek(0)
                msvcrt.locking(held.fileno(), msvcrt.LK_NBLCK, 1)
                return place / f"edge{number}", held
            except OSError:
                held.close()
        time.sleep(0.5)


@functools.cache
def works() -> bool:
    """Whether this PC can draw a world: tried once with a tiny one, which takes a second or two."""
    try:
        draw("particles", [(0.0, "gas")], 64, 64, 30, 0.1, DATA / "worlds/try")
        return True
    except (NoWorld, OSError) as error:
        print(f"No 3D worlds on this PC: {error}")
        return False


def picture_size(shape: str, quality: str) -> tuple[int, int]:
    """The same size as in ``clawkit/layout.py``, without loading Manim."""
    width, height = (float(x) for x in shape.split(":"))
    scale = {"480p": 480, "720p": 720, "1080p": 1080, "1440p": 1440, "4k": 2160}[quality] / min(width, height)
    return round(width * scale / 2) * 2, round(height * scale / 2) * 2
