"""Start Manim-Claw like a normal program: its own window, no terminal, no browser bar.

    pythonw engine/app.py

Windows always has Microsoft Edge, and Edge can show one page as a plain window. If neither Edge nor Chrome is
found, the page opens in the normal browser.
"""

from __future__ import annotations

import contextlib
import ctypes
import json
import subprocess
import sys
import time
import traceback
import urllib.request
import webbrowser
import winreg
from ctypes import wintypes
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
import serve  # noqa: E402
from generator.llm import DATA  # noqa: E402
from generator.studio import Studio  # noqa: E402

RUNNING = DATA / "app/running.json"  # where the open app can be reached
TITLES = ("Manim-Claw", "Making your video…", "Your video is ready")  # what the page calls its window, see App.tsx
USUAL = 47815  # the same address every time, so Windows and Edge remember that the microphone is allowed
QUIET = 150  # seconds without a sign of life from the page. A hidden window may only report once a minute


def find_browser() -> Path | None:
    for program in ("msedge.exe", "chrome.exe"):
        for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
            with contextlib.suppress(OSError):
                path = Path(winreg.QueryValue(root, rf"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\{program}"))
                if path.exists():
                    return path
    return None


def show_open_window() -> bool:
    """Bring the window that is already open to the front."""
    user, found = ctypes.windll.user32, []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def look(handle, _):
        title, kind = ctypes.create_unicode_buffer(200), ctypes.create_unicode_buffer(60)
        user.GetWindowTextW(handle, title, 200)
        user.GetClassNameW(handle, kind, 60)
        if user.IsWindowVisible(handle) and kind.value == "Chrome_WidgetWin_1" and title.value in TITLES:
            found.append(handle)
        return True

    user.EnumWindows(look, 0)
    if found:
        if user.IsIconic(found[0]):
            user.ShowWindow(found[0], 9)  # restore
        user.SetForegroundWindow(found[0])
    return bool(found)


def window_size() -> str:
    """Large, but never larger than the screen. Edge counts in the same scaled pixels as this program."""
    user = ctypes.windll.user32
    return f"{min(1320, int(user.GetSystemMetrics(0) * 0.92))},{min(880, int(user.GetSystemMetrics(1) * 0.9))}"


def open_window(address: str) -> subprocess.Popen | None:
    browser = find_browser()
    if browser is None:
        webbrowser.open(address)
        return None
    return subprocess.Popen([browser, f"--app={address}", f"--user-data-dir={DATA / 'window'}", f"--window-size={window_size()}", "--no-first-run",
                             "--no-default-browser-check", "--disable-background-mode", "--disable-sync", "--disable-background-networking", "--disable-component-update",
                             "--disable-domain-reliability", "--no-pings", "--disable-features=Translate,msEdgeStartupBoost,msEdgeCompose"])


def already_running() -> str | None:
    """The address of the open app, if it still answers."""
    with contextlib.suppress(OSError, ValueError, KeyError):
        address = json.loads(RUNNING.read_text("utf-8"))["address"]
        url = urlparse(address)
        request = urllib.request.Request(f"{url.scheme}://{url.netloc}/api/state", headers={"X-Claw-Key": parse_qs(url.query)["key"][0]})
        with urllib.request.urlopen(request, timeout=3) as answer:
            if answer.status == 200:
                return address
    return None


def wait_until_closed(window: subprocess.Popen | None, last_seen, pause=time.sleep) -> None:
    """Return when nobody looks at the app any more.

    The window is a program of its own, so it ends when people close it. But they may have opened the app a second time
    just before that. The new window then belongs to somebody else, and only its questions show that it is there.
    Seconds are counted and not measured, because a PC that wakes up again has not been closed.
    """
    closed, taken_over, seen, silent = window is None, window is None, last_seen(), 0
    while True:
        pause(1)
        if not closed:
            if window.poll() is None:
                continue
            closed, seen = True, last_seen()
        if last_seen() != seen:
            seen, silent, taken_over = last_seen(), 0, True
        silent += 1
        if silent > (QUIET if taken_over else 4):
            return


def main() -> None:
    if address := already_running():
        if not show_open_window():
            open_window(address)
        return
    studio = Studio()
    try:
        server, address = serve.start(studio, USUAL)
    except OSError:  # another program has it
        server, address = serve.start(studio)
    RUNNING.write_text(json.dumps({"address": address}), "utf-8")
    try:
        wait_until_closed(open_window(address), lambda: server.last_seen)
    finally:
        RUNNING.unlink(missing_ok=True)
        studio.close()
        server.shutdown()


if __name__ == "__main__":
    log = DATA / "logs/app.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    if sys.stderr is None:  # pythonw has no terminal
        sys.stdout = sys.stderr = log.open("w", encoding="utf-8", buffering=1)
    try:
        main()
    except Exception:  # noqa: BLE001 - without a terminal, this window is the only way to tell somebody
        traceback.print_exc()
        ctypes.windll.user32.MessageBoxW(None, f"Manim-Claw couldn't start.\n\nThe details are in this file:\n{log}", "Manim-Claw", 0x10)
