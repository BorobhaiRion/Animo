"""Start a program that Windows locks away: no personal files, no network, no other programs.

This is an AppContainer, the lock that Windows also uses for Store apps and browsers. The program inside can only read
what is marked for it (Windows itself, our Python, the scene kit) and only write into one folder of its own.
No administrator is needed. Windows keeps one small entry with the name below, and ``forget`` removes it.
"""

from __future__ import annotations

import ctypes
import msvcrt
import os
import random
import subprocess
import time
from ctypes import wintypes
from pathlib import Path

NAME = "ManimClaw.Scene"
EVERY_APP = "S-1-15-2-1"  # Windows: "all application packages"
_SUSPENDED, _UNICODE_ENV, _EXTENDED, _NO_WINDOW = 0x4, 0x400, 0x80000, 0x08000000
_HANDLE_LIST, _SECURITY = 0x20002, 0x20009
_NOT_FOUND = 2


class SandboxError(RuntimeError):
    """Windows did not lock the program away. It must not run then."""


class _Startup(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("reserved", wintypes.LPWSTR), ("desktop", wintypes.LPWSTR), ("title", wintypes.LPWSTR),
                *((name, wintypes.DWORD) for name in ("x", "y", "width", "height", "columns", "rows", "fill", "flags")),
                ("show", wintypes.WORD), ("reserved2_size", wintypes.WORD), ("reserved2", ctypes.c_void_p),
                ("stdin", wintypes.HANDLE), ("stdout", wintypes.HANDLE), ("stderr", wintypes.HANDLE), ("attributes", ctypes.c_void_p)]


class _Info(ctypes.Structure):
    _fields_ = [("process", wintypes.HANDLE), ("thread", wintypes.HANDLE), ("pid", wintypes.DWORD), ("tid", wintypes.DWORD)]


class _Capabilities(ctypes.Structure):
    _fields_ = [("sid", ctypes.c_void_p), ("capabilities", ctypes.c_void_p), ("count", wintypes.DWORD), ("reserved", wintypes.DWORD)]


def _library(name: str, **functions):
    library = ctypes.WinDLL(name, use_last_error=True)
    for function, (result, *arguments) in functions.items():
        getattr(library, function).restype, getattr(library, function).argtypes = result, arguments
    return library


_P, _H, _D, _B = ctypes.c_void_p, wintypes.HANDLE, wintypes.DWORD, wintypes.BOOL
_kernel = _library(
    "kernel32",
    InitializeProcThreadAttributeList=(_B, _P, _D, _D, _P), DeleteProcThreadAttributeList=(None, _P),
    UpdateProcThreadAttribute=(_B, _P, _D, ctypes.c_size_t, _P, ctypes.c_size_t, _P, _P),
    CreateProcessW=(_B, wintypes.LPCWSTR, wintypes.LPWSTR, _P, _P, _B, _D, _P, wintypes.LPCWSTR, _P, _P),
    ResumeThread=(_D, _H), TerminateProcess=(_B, _H, wintypes.UINT), WaitForSingleObject=(_D, _H, _D),
    GetExitCodeProcess=(_B, _H, _P), CloseHandle=(_B, _H), LocalFree=(_P, _P),
)
_security = _library(
    "advapi32", ConvertSidToStringSidW=(_B, _P, _P), FreeSid=(_P, _P), OpenProcessToken=(_B, _H, _D, _P),
    GetTokenInformation=(_B, _H, ctypes.c_int, _P, _D, _P),
    GetNamedSecurityInfoW=(_D, wintypes.LPCWSTR, ctypes.c_int, _D, _P, _P, _P, _P, _P),
    ConvertSecurityDescriptorToStringSecurityDescriptorW=(_B, _P, _D, _D, _P, _P),
)
_profiles = _library(
    "userenv", DeriveAppContainerSidFromAppContainerName=(ctypes.c_long, wintypes.LPCWSTR, _P), DeleteAppContainerProfile=(ctypes.c_long, wintypes.LPCWSTR),
    CreateAppContainerProfile=(ctypes.c_long, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.LPCWSTR, _P, _D, _P),
)


def _must(done, what: str) -> None:
    if not done:
        raise SandboxError(f"{what}: {ctypes.WinError(ctypes.get_last_error())}")


def _permit(folder: Path, sid: str, rights: str) -> None:
    done = subprocess.run([Path(os.environ["SystemRoot"], "System32/icacls.exe"), str(folder), "/grant", f"*{sid}:(OI)(CI){rights}", "/Q"],
                          capture_output=True, creationflags=_NO_WINDOW)
    if done.returncode:
        raise SandboxError(f"No permission could be set for {folder.name}.")


def _permissions(folder: Path) -> str:
    found, text = _P(), wintypes.LPWSTR()
    if _security.GetNamedSecurityInfoW(str(folder), 1, 4, None, None, None, None, ctypes.byref(found)):
        return ""
    _security.ConvertSecurityDescriptorToStringSecurityDescriptorW(found, 1, 4, ctypes.byref(text), None)
    permissions = text.value or ""
    _kernel.LocalFree(text)
    _kernel.LocalFree(found)
    return permissions


def may_read(folder: Path) -> None:
    """Let locked-away programs read a folder of the app. Windows remembers it, so it takes time only once."""
    if ";;;AC)" not in _permissions(folder):
        _permit(folder, EVERY_APP, "RX")


def _identity() -> _P:
    sid = _P()
    if _profiles.DeriveAppContainerSidFromAppContainerName(NAME, ctypes.byref(sid)):
        raise SandboxError("Windows gave the program no identity.")
    return sid


def _register() -> None:
    """Make the entry in Windows. Only when it is missing: if two programs do this at once, Windows can remove it again."""
    sid = _P()
    if not _profiles.CreateAppContainerProfile(NAME, "Manim-Claw scenes", "Keeps scenes away from your files and the internet", None, 0, ctypes.byref(sid)):
        _security.FreeSid(sid)


def forget() -> None:
    """Remove the entry in Windows. The next video makes it again."""
    _profiles.DeleteAppContainerProfile(NAME)


class LockedProcess:
    """Like subprocess.Popen, as far as Child needs it, but inside an AppContainer. It is not running before ``resume``."""

    def __init__(self, command: list[str], folder: Path, output, env: dict[str, str], waits: bool = False):
        self.stdin = None
        self._thread = self._handle = None
        sid, text = _identity(), wintypes.LPWSTR()
        attributes, theirs = None, None
        try:
            _must(_security.ConvertSidToStringSidW(sid, ctypes.byref(text)), "identity")
            _permit(folder, text.value, "M")
            _kernel.LocalFree(text)
            if waits:
                theirs, ours = os.pipe()
                self.stdin = os.fdopen(ours, "wb")
            else:
                theirs = os.open(os.devnull, os.O_RDONLY)
            handles = (_H * 2)(msvcrt.get_osfhandle(theirs), msvcrt.get_osfhandle(output.fileno()))
            for handle in handles:
                os.set_handle_inheritable(handle, True)
            size = ctypes.c_size_t()
            _kernel.InitializeProcThreadAttributeList(None, 2, 0, ctypes.byref(size))
            attributes = ctypes.create_string_buffer(size.value)
            _must(_kernel.InitializeProcThreadAttributeList(attributes, 2, 0, ctypes.byref(size)), "attributes")
            lock = _Capabilities(sid, None, 0, 0)  # no capability at all, so also no network
            _must(_kernel.UpdateProcThreadAttribute(attributes, 0, _SECURITY, ctypes.byref(lock), ctypes.sizeof(lock), None, None), "lock")
            _must(_kernel.UpdateProcThreadAttribute(attributes, 0, _HANDLE_LIST, handles, ctypes.sizeof(handles), None, None), "handles")
            start = _Startup(cb=ctypes.sizeof(_Startup), flags=0x100, stdin=handles[0], stdout=handles[1], stderr=handles[1],
                             attributes=ctypes.addressof(attributes))
            block = ctypes.create_unicode_buffer("".join(f"{k}={v}\0" for k, v in sorted(env.items(), key=lambda p: p[0].upper())) + "\0")
            info = _Info()
            for pause in (0.05, 0.1, 0.2, 0.4, 0.8, 0):
                started = _kernel.CreateProcessW(command[0], ctypes.create_unicode_buffer(subprocess.list2cmdline(command)), None, None, True,
                                                 _SUSPENDED | _UNICODE_ENV | _EXTENDED | _NO_WINDOW, block, str(folder), ctypes.byref(start), ctypes.byref(info))
                if started or ctypes.get_last_error() != _NOT_FOUND or not pause:
                    break
                _register()  # the first start on this PC, or the entry is gone
                time.sleep(pause * random.random())  # so that two programs do not stay in step
            _must(started, "start")
            self._handle, self._thread, self.pid = info.process, info.thread, info.pid
            for handle in handles:
                os.set_handle_inheritable(handle, False)
            if not self.locked():
                self.kill()
                raise SandboxError("Windows started the program without the lock.")
        except BaseException:
            if self.stdin:
                self.stdin.close()
            raise
        finally:
            if attributes:
                _kernel.DeleteProcThreadAttributeList(attributes)
            if theirs is not None:
                os.close(theirs)
            _security.FreeSid(sid)

    def locked(self) -> bool:
        token, answer, size = _H(), _D(), _D()
        _must(_security.OpenProcessToken(self._handle, 0x8, ctypes.byref(token)), "token")
        try:
            _must(_security.GetTokenInformation(token, 29, ctypes.byref(answer), 4, ctypes.byref(size)), "token")  # TokenIsAppContainer
        finally:
            _kernel.CloseHandle(token)
        return bool(answer.value)

    def resume(self) -> None:
        _kernel.ResumeThread(self._thread)

    def poll(self) -> int | None:
        if self._handle is None or _kernel.WaitForSingleObject(self._handle, 0):
            return None if self._handle else 0
        code = _D()
        _kernel.GetExitCodeProcess(self._handle, ctypes.byref(code))
        return code.value

    def kill(self) -> None:
        _kernel.TerminateProcess(self._handle, 1)

    def wait(self, seconds: float) -> None:
        _kernel.WaitForSingleObject(self._handle, int(seconds * 1000))

    def close(self) -> None:
        if self.stdin:
            try:
                self.stdin.close()
            except OSError:
                pass
        for handle in (self._thread, self._handle):
            if handle:
                _kernel.CloseHandle(handle)
        self._thread = self._handle = None
