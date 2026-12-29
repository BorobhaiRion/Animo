"""The engine as a private service for the app window.

    python engine/serve.py            open the app in a browser
    python engine/serve.py --port 0 --quiet   for the desktop shell: prints one JSON line with the address

It only listens on this computer. Every request needs the key from the start address.
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import re
import secrets
import sys
import threading
import time
import webbrowser
from http import cookies
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from generator import models  # noqa: E402
from generator.studio import Studio, UserError  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PAGES = ROOT / "apps/desktop/dist"  # built from src, and part of the download, so nobody needs Node.js to use the app
FILES = ROOT / "apps/desktop/public"  # icons and example videos
_SOURCE = "https://github.com/BorobhaiRion/Animo"
LINKS = {"source": _SOURCE, "licences": f"{_SOURCE}/blob/main/docs/third-party.md"}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "manim-claw"
    studio: Studio
    key: str
    hosts: set[str]
    cookie: str  # one name per running app, because browsers share cookies between ports

    def log_message(self, *_):
        pass

    # -- plumbing ----------------------------------------------------------------------

    def _allowed(self) -> bool:
        """Only this app may use the service: right host name, right key, right page."""
        self.server.last_seen = time.monotonic()
        if self.headers.get("Host") not in self.hosts:
            return False
        origin = self.headers.get("Origin")
        if origin and urlparse(origin).netloc not in self.hosts:
            return False
        jar = cookies.SimpleCookie(self.headers.get("Cookie", ""))
        given = jar[self.cookie].value if self.cookie in jar else self.headers.get("X-Claw-Key", "")
        return secrets.compare_digest(given.encode(), self.key.encode())

    def _send(self, status: int, body: bytes, kind: str, **headers) -> None:
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'")
        for name, value in headers.items():
            self.send_header(name.replace("_", "-"), value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, data, status: int = 200) -> None:
        self._send(status, json.dumps(data, ensure_ascii=False).encode(), "application/json; charset=utf-8", Cache_Control="no-store")

    def _handle(self, action) -> None:
        try:
            action()
        except (UserError, models.ModelError, ValueError) as error:
            self._json({"error": str(error)}, 400)
        except (ConnectionError, TimeoutError):
            pass  # the window was closed
        except Exception as error:  # noqa: BLE001
            print(f"{type(error).__name__}: {error}", file=sys.stderr)
            self._json({"error": "Something went wrong. Try again."}, 500)

    # -- reading -----------------------------------------------------------------------

    def do_GET(self) -> None:
        url = urlparse(self.path)
        start = parse_qs(url.query).get("key", [""])[0]
        if start and self.headers.get("Host") in self.hosts and secrets.compare_digest(start.encode(), self.key.encode()):
            # Swap the key in the address for a cookie, so it does not stay in the history.
            self._send(303, b"", "text/plain", Location="/", Set_Cookie=f"{self.cookie}={self.key}; HttpOnly; SameSite=Strict; Path=/")
        elif not self._allowed():
            self._send(403, b"Open Manim-Claw from its own window.", "text/plain; charset=utf-8")
        else:
            self._handle(lambda: self._get(unquote(url.path)))

    def _get(self, path: str) -> None:
        if path == "/api/state":
            self._json(self.studio.state())
        elif match := re.fullmatch(r"/api/projects/(\w+)", path):
            self._json(self.studio.project(match[1]))
        elif match := re.fullmatch(r"/videos/(\w+)/(v\d+)", path):
            self._file(self.studio.video(match[1], match[2]))
        elif match := re.fullmatch(r"/posters/(\w+)/(v\d+)", path):
            self._file(self.studio.poster(match[1], match[2]), "image/jpeg")
        elif match := re.fullmatch(r"/pictures/(\w+)/(\d+)", path):
            self._file(self.studio.picture(match[1], int(match[2])), "image/png")
        elif not path.startswith("/api/"):
            found = ((folder / path.lstrip("/")).resolve() for folder in (PAGES, FILES))
            page = next((f for f in found if f.is_file() and {PAGES.resolve(), FILES.resolve()} & set(f.parents)), PAGES / "index.html")
            if not page.exists():
                raise UserError("The app pages are missing. Run: npm run build, in apps/desktop")
            self._file(page, mimetypes.guess_type(page.name)[0] or "application/octet-stream")
        else:
            self._json({"error": "Not found."}, 404)

    def _file(self, path: Path, kind: str = "video/mp4") -> None:
        """Send a file, or the part the player asks for. If the window has it already and it has not changed, it is not sent again."""
        about = path.stat()
        size, mark = about.st_size, f'"{about.st_mtime_ns:x}-{about.st_size:x}"'
        if self.headers.get("If-None-Match") == mark:
            self._send(304, b"", kind, ETag=mark, Cache_Control="no-cache")
            return
        first, last, status = 0, size - 1, 200
        if match := re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", "")):
            status = 206
            if match[1]:
                first, last = int(match[1]), min(int(match[2] or last), last)
            elif match[2]:
                first = max(0, size - int(match[2]))
            if first > last:
                self._send(416, b"", "text/plain", Content_Range=f"bytes */{size}")
                return
        with path.open("rb") as f:
            f.seek(first)
            body = f.read(max(0, last - first + 1))
        extra = {"Content_Range": f"bytes {first}-{last}/{size}"} if status == 206 else {}
        self._send(status, body, kind, Accept_Ranges="bytes", ETag=mark, Cache_Control="no-cache", **extra)

    # -- changing ----------------------------------------------------------------------

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length") or 0)
        limit = 40_000_000 if re.fullmatch(r"/api/(projects(/\w+/pictures)?|document|listen)", urlparse(self.path).path) else 100_000  # room for pictures
        if not self._allowed() or length > limit or not (self.headers.get("Content-Type") or "").startswith("application/json"):
            self.close_connection = True
            self.rfile.read(min(length, 200_000))  # hanging up in the middle would hide the answer
            self._send(403, b"Not allowed.", "text/plain")
            return
        body = self.rfile.read(length)
        self._handle(lambda: self._post(urlparse(self.path).path, json.loads(body or b"{}")))

    def _post(self, path: str, data: dict) -> None:
        studio, answer = self.studio, {}
        if path == "/api/projects":
            answer = {"id": studio.create(str(data.get("prompt", "")), str(data.get("shape", "16:9")), int(data.get("seconds", 20)), str(data.get("name", "")),
                                          str(data.get("quality", "720p")), data.get("pictures") or [], str(data.get("style") or "night"),
                                          str(data.get("voice") or ""), bool(data.get("check_plan")), str(data.get("mode") or "thorough"), data.get("document") or None, str(data.get("tone") or "learn"), str(data.get("whom") or ""))}
        elif path == "/api/document":
            answer = studio.look_into(data)
        elif match := re.fullmatch(r"/api/projects/(\w+)/pictures", path):
            studio.add_picture(match[1], data)
        elif match := re.fullmatch(r"/api/projects/(\w+)/(versions|save|forget|show|plan|answers|subtitles|code|rename|opinion)", path):
            project = match[1]
            if match[2] == "versions":
                studio.add_version(project, str(data.get("kind")), data.get("base"), text=data.get("text", ""),
                                   shape=data.get("shape"), changes=data.get("changes", {}), style=data.get("style"), voice=data.get("voice"))
            elif match[2] == "rename":
                studio.rename(project, str(data.get("title", "")))
            elif match[2] == "plan":
                studio.continue_plan(project, str(data.get("version")), list(data.get("plan") or []))
            elif match[2] == "opinion":
                studio.judge(project, str(data.get("version")), data.get("good") if isinstance(data.get("good"), bool) else None, list(data.get("wrong") or []), list(data.get("reasons") or []), str(data.get("text") or ""))
            elif match[2] == "answers":
                studio.answer(project, str(data.get("version")), list(data.get("answers") or []))
            elif match[2] == "subtitles":
                answer = studio.subtitles(project, str(data.get("version")))
            elif match[2] == "code":
                answer = studio.code(project, str(data.get("version")))
            elif match[2] == "save":
                answer = studio.save(project, str(data.get("version")), str(data.get("quality")), int(data.get("fps", 30)))
            elif match[2] == "show":
                studio.show_output(project)
            else:
                studio.forget(project)
        elif path == "/api/stop":
            studio.stop(data.get("project"))
        elif path == "/api/defaults":
            studio.set_defaults(data)
        elif path == "/api/lessons/forget":
            studio.forget_lessons()
        elif path == "/api/place":
            studio.choose_place()
        elif path == "/api/page":
            webbrowser.open(LINKS[str(data.get("page"))])  # in the browser people normally use, not in the app's window
        elif path == "/api/open":
            answer = {"id": studio.open_project()}
        elif path == "/api/model":
            studio.choose_model(str(data.get("id")))
        elif path == "/api/step":
            studio.choose_step(str(data.get("step")), str(data.get("id") or ""))
        elif path == "/api/models/download":
            studio.download_model(str(data.get("id")))
        elif path == "/api/listen":
            answer = {"text": studio.listen(str(data.get("sound") or ""), bool(data.get("more")))}
        elif path == "/api/listen/begin":
            studio.begin_listening()
        elif path == "/api/listen/download":
            studio.download_listen()
        elif path == "/api/voice/download":
            studio.download_voice()
        elif path == "/api/models/stop":
            studio.stop_download()
        elif path == "/api/models/add":
            answer = {"id": models.add_own(str(data.get("link", "")))["id"]}
        else:
            self._json({"error": "Not found."}, 404)
            return
        self._json(answer)


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 64  # a page with many small pictures asks for all of them at once
    last_seen = 0.0  # when the page asked for something, so the app knows that somebody still looks at it

    def handle_error(self, request, client_address) -> None:
        if not isinstance(sys.exception(), ConnectionError):  # players close connections all the time
            super().handle_error(request, client_address)


def start(studio: Studio, port: int = 0) -> tuple[ThreadingHTTPServer, str]:
    key = secrets.token_urlsafe(24)
    handler = type("ClawHandler", (Handler,), {"studio": studio, "key": key})
    server = Server(("127.0.0.1", port), handler)
    handler.cookie = f"claw{server.server_port}"
    handler.hosts = {f"127.0.0.1:{server.server_port}", f"localhost:{server.server_port}"}
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_port}/?key={key}"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--quiet", action="store_true")
    a = parser.parse_args()
    studio = Studio()
    server, address = start(studio, a.port)
    print(json.dumps({"address": address}), flush=True)
    if not a.quiet:
        webbrowser.open(address)
        print("Manim-Claw is running. Press Ctrl+C to close it.", flush=True)
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        pass
    finally:
        studio.close()
        server.shutdown()


if __name__ == "__main__":
    main()
