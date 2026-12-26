"""Start helper programs that can be stopped at any time and never outlive the app."""

from __future__ import annotations

import contextlib
import ctypes
import subprocess
import sys
import threading
from ctypes import wintypes
from pathlib import Path


class Cancelled(Exception):
    """The user pressed Stop."""


class Cancel:
    """A stop signal that can be shared between threads."""

    def __init__(self):
        self._event = threading.Event()
        self._actions: list = []

    def cancel(self) -> None:
        self._event.set()
        for action in list(self._actions):
            with contextlib.suppress(Exception):
                action()

    def check(self) -> None:
        if self._event.is_set():
            raise Cancelled

    @contextlib.contextmanager
    def on_cancel(self, action):
        self._actions.append(action)
        try:
            self.check()
            yield
        finally:
            self._actions.remove(action)


class _BasicLimits(ctypes.Structure):
    _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64), ("PerJobUserTimeLimit", ctypes.c_int64),
                ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
                ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
                ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD), ("SchedulingClass", wintypes.DWORD)]


class _ExtendedLimits(ctypes.Structure):
    _fields_ = [("Basic", _BasicLimits), ("IoInfo", ctypes.c_uint64 * 6), ("ProcessMemoryLimit", ctypes.c_size_t),
                ("JobMemoryLimit", ctypes.c_size_t), ("PeakProcessMemoryUsed", ctypes.c_size_t),
                ("PeakJobMemoryUsed", ctypes.c_size_t)]


_ONE_PROCESS, _JOB_MEMORY, _KILL_ON_CLOSE = 0x8, 0x200, 0x2000


def is_running(pid: str) -> bool:
    """Whether a program with this number is running. Anything that is no number is not."""
    if not pid.isdecimal():
        return False
    if sys.platform != "win32":
        return Path("/proc", pid).exists()
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.restype = wintypes.HANDLE
    handle = kernel.OpenProcess(0x100000, False, int(pid) & 0xFFFFFFFF)  # only to wait for it
    if not handle:
        return ctypes.get_last_error() == 5  # it is there, but belongs to someone else
    try:
        return kernel.WaitForSingleObject(wintypes.HANDLE(handle), 0) != 0
    finally:
        kernel.CloseHandle(wintypes.HANDLE(handle))


class Child:
    """A process in a Windows job object.

    Windows ends it when this program ends, even after a crash. ``memory_gb`` caps its
    memory, and ``alone`` stops it from starting other programs. With ``waits`` it can be told something later.
    With ``locked_in`` it can only write into that folder, and sees no personal files and no network.
    """

    def __init__(self, command, output, cwd=None, env=None, memory_gb: float | None = None, alone: bool = False, waits: bool = False,
                 locked_in: Path | None = None):
        self._args = ([str(c) for c in command], output, cwd, env)
        self._memory, self._alone, self._waits, self._box = memory_gb, alone, waits, locked_in
        self._job = None
        self._process: subprocess.Popen | None = None

    def __enter__(self) -> "Child":
        command, output, cwd, env = self._args
        if self._box and sys.platform == "win32":
            from .sandbox import LockedProcess

            self._process = LockedProcess(command, self._box, output, env or {}, self._waits)
            self._limit()  # it has not run a single step yet
            self._process.resume()
            return self
        self._process = subprocess.Popen(command, stdin=subprocess.PIPE if self._waits else subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT, cwd=cwd,
                                         env=env, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if sys.platform == "win32":
            self._limit()
        return self

    def _limit(self) -> None:
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.CreateJobObjectW.restype = wintypes.HANDLE
        kernel.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
        kernel.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        limits = _ExtendedLimits()
        limits.Basic.LimitFlags = _KILL_ON_CLOSE
        if self._memory:
            limits.Basic.LimitFlags |= _JOB_MEMORY
            limits.JobMemoryLimit = int(self._memory * 2**30)
        if self._alone:
            limits.Basic.LimitFlags |= _ONE_PROCESS
            limits.Basic.ActiveProcessLimit = 1
        self._job = kernel.CreateJobObjectW(None, None)
        done = (self._job and kernel.SetInformationJobObject(self._job, 9, ctypes.byref(limits), ctypes.sizeof(limits))
                and kernel.AssignProcessToJobObject(self._job, int(self._process._handle)))
        if done and self._box:  # no clipboard, no windows of other programs, no shutting down
            done = kernel.SetInformationJobObject(self._job, 4, ctypes.byref(wintypes.DWORD(0xFF)), 4)
        if not done:
            error = ctypes.WinError(ctypes.get_last_error())
            self.__exit__()
            raise error

    def tell(self, text: str) -> None:
        self._process.stdin.write(f"{text}\n".encode())
        self._process.stdin.close()

    def poll(self) -> int | None:
        return self._process.poll()

    def __exit__(self, *_) -> None:
        if self._process.poll() is None:
            self._process.kill()
            self._process.wait(10)
        if self._job:
            ctypes.WinDLL("kernel32").CloseHandle(wintypes.HANDLE(self._job))
            self._job = None
        if self._box and hasattr(self._process, "close"):
            self._process.close()
