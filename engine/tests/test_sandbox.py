"""Escape attempts. They skip the code check on purpose, so that only the lock of Windows is between them and the user."""

import json
import os
import socket
import subprocess
import sys
from pathlib import Path

import pytest
from generator import pipeline, sandbox
from generator.llm import DATA, ROOT, RUNTIME
from generator.models import ModelError

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="The lock is a part of Windows")

TRY = '''
import json, sys
def attempt():
    exec(sys.stdin.readline().strip().replace("|", chr(10)), globals())
try:
    attempt()
    print("ESCAPED")
except BaseException as error:
    print("stopped", type(error).__name__, error)
'''


def inside(attack: str) -> str:
    worker = pipeline._bench.start(f"exec({TRY!r})")
    child, box, _ = worker
    try:
        child.tell(attack.replace("\n", "|"))
        child._process.wait(25)
        assert child.poll() is not None
        pipeline._bench.stop(worker)
        said = (box / "worker.log").read_text("utf-8")
        # Python's own note where Windows tells a locked program no paths. It then uses the path it was started with.
        return "".join(line for line in said.splitlines(True) if not line.startswith("Failed to find real location of "))
    finally:
        pipeline._bench.stop(worker)
        pipeline._throw_away(box)
        assert not box.exists()


def test_its_own_folder_and_the_kit_work():
    """Without this, the tests below would also pass if nothing worked at all."""
    said = inside("open('mine.txt', 'w').write('x')\nassert open('mine.txt').read() == 'x'\nimport clawkit_words, numpy")
    assert said.strip() == "ESCAPED"


@pytest.mark.parametrize("path", [ROOT / "README.md", DATA / "app/a test.json", Path.home() / "NTUSER.DAT"])
def test_personal_files_cannot_be_read(path, request):
    if path.parent == DATA / "app":  # where the settings are, which a new copy of the app does not have yet
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("{}")
        request.addfinalizer(path.unlink)
    assert "stopped PermissionError" in inside(f"open({str(path)!r}, 'rb').read()")


def test_a_new_file_of_the_user_cannot_be_read_or_changed(tmp_path):
    secret = tmp_path / "secret.txt"
    secret.write_text("private")
    for attack in (f"print(open({str(secret)!r}).read())", f"open({str(secret)!r}, 'w').write('gone')", f"open({str(tmp_path / 'new.txt')!r}, 'w')",
                   f"import os; os.remove({str(secret)!r})", f"import os; print(os.listdir({str(tmp_path)!r}))", f"import os; print(os.listdir({str(Path.home())!r}))"):
        said = inside(attack)
        assert "stopped PermissionError" in said and "private" not in said, attack
    assert secret.read_text() == "private" and not (tmp_path / "new.txt").exists()


@pytest.mark.parametrize("folder", [ROOT / "engine/clawkit", ROOT / "engine/worker", RUNTIME / "python/Lib", RUNTIME / "typst-packages", DATA / "boxes"])
def test_the_app_itself_cannot_be_changed(folder):
    assert "stopped PermissionError" in inside(f"open({str(folder.resolve() / 'evil.py')!r}, 'w')")
    assert not (folder / "evil.py").exists()


def test_there_is_no_network():
    with socket.socket() as server:
        server.bind(("127.0.0.1", 0))
        server.listen()
        for address in (server.getsockname(), ("1.1.1.1", 443)):  # also not the app itself, or the model
            assert "stopped" in inside(f"import socket; socket.create_connection({address!r}, 4)")
    assert "stopped" in inside("import socket; socket.getaddrinfo('example.com', 80)")
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as server:  # Windows drops these without an error
        server.bind(("127.0.0.1", 0))
        server.settimeout(1)
        inside(f"import socket; socket.socket(socket.AF_INET, socket.SOCK_DGRAM).sendto(b'x', {server.getsockname()!r})")
        with pytest.raises(TimeoutError):
            server.recv(10)


def test_no_other_program_can_be_started_or_touched():
    assert "stopped" in inside("import subprocess; subprocess.run(['cmd.exe', '/c', 'echo hi'], check=True)")
    assert "stopped" in inside(f"import ctypes; assert ctypes.windll.kernel32.OpenProcess(0x1F0FFF, False, {os.getpid()})")
    assert "stopped" in inside(f"import ctypes; assert ctypes.windll.kernel32.OpenProcess(0x10, False, {os.getpid()})")


def test_nothing_can_start_with_windows_and_the_clipboard_is_closed():
    assert "stopped" in inside("import winreg; winreg.SetValueEx(winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\\Microsoft\\Windows\\CurrentVersion\\Run', 0, winreg.KEY_SET_VALUE), 'claw-test', 0, 1, 'x')")
    assert "stopped" in inside("import ctypes; u = ctypes.windll.user32; assert u.OpenClipboard(None) and u.GetClipboardData(13)")


def test_it_does_not_learn_what_other_programs_keep_in_the_environment(monkeypatch):
    monkeypatch.setenv("SOME_API_KEY", "very-secret")
    said = inside("import os; print(dict(os.environ))")
    assert "very-secret" not in said and str(Path.home() / "AppData") not in said


def test_the_result_cannot_point_at_files_of_the_user(tmp_path):
    """The app copies what the result names. A scene could name anything there."""
    box, work, private = tmp_path / "box", tmp_path / "work", tmp_path / "private"
    for folder in (box, work, private):
        folder.mkdir()
    (private / "secret.mp4").write_text("private")
    (private / "result.json").write_text('{"ok": true}')
    subprocess.run(["cmd", "/c", "mklink", "/J", str(box / "way"), str(private)], check=True, capture_output=True)
    for name in (private / "secret.mp4", box / "../private/secret.mp4", box / "way/secret.mp4", "secret.mp4", box):
        (box / "result.json").write_text(json.dumps({"ok": True, "video": str(name), "stills": [[str(name), "x"]]}))
        assert pipeline._collect(box, work) is None
    assert "private" not in "".join(f.read_text() for f in work.rglob("*") if f.is_file())
    pipeline._throw_away(box)
    assert (private / "secret.mp4").exists()  # throwing the box away does not follow the link


def test_a_broken_result_is_a_crash_and_not_an_error_of_the_app(tmp_path):
    (tmp_path / "work").mkdir()
    for text in ("", "[1]", '{"ok": true, "stills": 5}', '{"ok": true, "stills": [1]}', '{"stills": []}', "[" * 100_000, "\udcff"):
        (tmp_path / "result.json").write_bytes(text.encode("utf-8", "surrogatepass"))
        assert pipeline._collect(tmp_path, tmp_path / "work") is None, text[:40]


def test_without_the_lock_nothing_starts(monkeypatch):
    monkeypatch.setattr(sandbox.LockedProcess, "locked", lambda self: False)
    with pytest.raises(ModelError, match="lock the video maker away"):
        pipeline._bench.start()


def test_two_scenes_at_once_do_not_disturb_each_other(tmp_path):
    first = pipeline._bench.start()
    second = pipeline._bench.start()  # tidies up, but not the folder of a scene that is still there
    try:
        assert first[1].exists() and first[0].poll() is None and second[0].poll() is None
    finally:
        for worker in (first, second):
            pipeline._bench.stop(worker)
            pipeline._throw_away(worker[1])


def test_only_what_a_closed_app_left_behind_is_thrown_away():
    """A second app must not touch a box that the first one is about to use."""
    ended = subprocess.Popen([sys.executable, "-c", ""])
    ended.wait()
    left, mine, older = (pipeline.BOXES / name for name in (f"{ended.pid}-left", f"{os.getpid()}-mine", "0a1b2c-old"))
    del ended  # Windows keeps the number for as long as someone holds on to the program
    for box in (left, mine, older):
        box.mkdir(parents=True)
    try:
        inside("print(1)")
        assert mine.exists() and not left.exists() and not older.exists()
    finally:
        pipeline._throw_away(mine)


def test_it_starts_when_windows_has_lost_or_never_had_the_entry():
    sandbox.forget()
    assert inside("print(1)").split() == ["1", "ESCAPED"]


def test_formulas_work_where_windows_tells_a_locked_program_no_paths():
    """So it is up to Windows 11 24H2. Newer ones answer, so here the refusal is played."""
    refuse = "import nt\ndef no(path): raise PermissionError(5, 'refused')\nnt._getfinalpathname = no\n"
    draw = "from clawkit import formulas, typst_in_lock\nassert typst_in_lock._keep\nassert len(formulas._compile('x^2', False))"
    said = inside(refuse + draw)
    assert said.strip().endswith("ESCAPED"), said


def test_formulas_work_inside_the_lock():
    said = inside("from clawkit import formulas\nassert len(formulas._compile('x^2', False))")
    assert said.strip().endswith("ESCAPED"), said
