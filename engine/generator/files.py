"""Folders on the user's PC: where projects live, and choosing one."""

from __future__ import annotations

import ctypes
import re
import subprocess
import sys
import uuid
from pathlib import Path

_DOCUMENTS = uuid.UUID("FDD39AD0-238F-46AF-ADB4-6C85480369C7")


def documents_folder() -> Path:
    """The Documents folder, also when it was moved to another drive or to OneDrive."""
    pointer = ctypes.c_wchar_p()
    failed = ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.c_char_p(_DOCUMENTS.bytes_le), 0, None, ctypes.byref(pointer))
    try:
        return Path(pointer.value) if not failed and pointer.value else Path.home() / "Documents"
    finally:
        ctypes.windll.ole32.CoTaskMemFree(pointer)


def safe_name(title: str, limit: int = 60) -> str:
    """A title as a valid Windows file name."""
    name = " ".join(re.sub(r'[<>:"/\\|?*\x00-\x1f]', " ", title).split())
    if len(name) > limit:
        name = name[:limit].rsplit(" ", 1)[0] if " " in name[:limit] else name[:limit]
    name = name.strip(" .") or "Video"
    return f"Video {name}" if re.fullmatch(r"(?i)(con|prn|aux|nul|com\d|lpt\d)(\..*)?", name) else name


def free_path(folder: Path, name: str, ending: str = "") -> Path:
    """A path that does not exist yet: "Name", "Name (2)", and so on."""
    path, number = folder / f"{name}{ending}", 1
    while path.exists():
        number += 1
        path = folder / f"{name} ({number}){ending}"
    return path


def can_write(folder: Path) -> bool:
    """Try it. Asking Windows for permissions gives wrong answers for synced or protected folders."""
    probe = folder / f".manim-claw-{uuid.uuid4().hex}"
    try:
        folder.mkdir(parents=True, exist_ok=True)
        probe.write_bytes(b"")
        probe.unlink()
        return True
    except OSError:
        return False


def ask_for_folder(title: str, start: Path) -> Path | None:
    """Show the normal Windows folder window. None if the user cancels."""
    code = ("import sys, tkinter as tk; from tkinter import filedialog as f; r = tk.Tk(); r.withdraw(); r.attributes('-topmost', True); "
            "sys.stdout.reconfigure(encoding='utf-8'); print(f.askdirectory(parent=r, title=sys.argv[1], initialdir=sys.argv[2], mustexist=True))")
    done = subprocess.run([sys.executable, "-c", code, title, str(start)], capture_output=True, encoding="utf-8",
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    chosen = done.stdout.strip()
    return Path(chosen) if done.returncode == 0 and chosen else None


def show_folder(path: Path) -> None:
    subprocess.Popen(["explorer", str(path)])
