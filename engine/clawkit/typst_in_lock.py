"""Let Typst work inside the lock of Windows (see generator/sandbox.py).

Typst asks Windows for the full path of its folder before it does anything. Up to Windows 11 24H2, Windows refuses this
question to every locked program, for every folder, so no formula could be drawn. Here Typst gets the answer from us:
the folder it already works in. It gains no access by this, because Windows still checks every file it opens.
"""

from __future__ import annotations

import ctypes
import os
import sys
from ctypes import wintypes

_QUESTION = b"GetFinalPathNameByHandleW"
_keep = []  # Windows calls our answer later, so it must not be thrown away


def _slot(module: int) -> int | None:
    """Where a loaded library keeps the address of the Windows function. This is its import table (PE format, 64 bit)."""
    def number(place: int, size: int = 4) -> int:
        return int.from_bytes(ctypes.string_at(place, size), "little")

    table = number(module + number(module + 0x3C) + 24 + 112 + 8)
    entry = module + table
    while table and (names := number(entry)):
        names, slots = module + names, module + number(entry + 16)
        while name := number(names, 8):
            if not name >> 63 and ctypes.string_at(module + name + 2) == _QUESTION:
                return slots
            names, slots = names + 8, slots + 8
        entry += 20
    return None


def refused() -> bool:
    if sys.platform != "win32":
        return False
    import nt

    try:
        nt._getfinalpathname(os.getcwd())
    except PermissionError:
        return True
    return False


def answer_for(library) -> bool:
    """Answer the question for this one library. Everything else in the program still asks Windows."""
    kernel = ctypes.WinDLL("kernel32")
    kernel.VirtualProtect.argtypes = [ctypes.c_void_p, ctypes.c_size_t, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
    slot = _slot(ctypes.PyDLL(library.__file__)._handle)
    if not slot:
        return False

    @ctypes.WINFUNCTYPE(wintypes.DWORD, wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD)
    def answer(_, place, size, __):
        path = "\\\\?\\" + os.getcwd()
        if len(path) >= size:
            return len(path) + 1  # this is how Windows asks for more room
        ctypes.memmove(place, ctypes.create_unicode_buffer(path), 2 * len(path) + 2)
        return len(path)

    before = wintypes.DWORD()
    if not kernel.VirtualProtect(slot, 8, 0x04, ctypes.byref(before)):
        return False
    ctypes.c_void_p.from_address(slot).value = ctypes.cast(answer, ctypes.c_void_p).value
    kernel.VirtualProtect(slot, 8, before, ctypes.byref(before))
    _keep.append(answer)
    return True
