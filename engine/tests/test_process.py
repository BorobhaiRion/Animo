"""Helper programs stop when asked and cannot start others."""

import sys
import threading
import time

import pytest
from generator import pipeline
from generator.process import Cancel, Cancelled, Child
from generator.texts import list_texts, replace_texts, with_finished_words

LOOP = "from clawkit import *\nclass Video(ClawScene):\n    def construct(self):\n        while True: pass\n"


def python(tmp_path, code, **limits):
    with (tmp_path / "out.txt").open("w") as out, Child([sys.executable, "-c", code], out, **limits) as child:
        deadline = time.monotonic() + 15
        while child.poll() is None and time.monotonic() < deadline:
            time.sleep(0.02)
        code = child.poll()
    return code, (tmp_path / "out.txt").read_text()


def test_a_limited_process_cannot_start_programs(tmp_path):
    code, output = python(tmp_path, "import time; time.sleep(.3); import subprocess; subprocess.run(['cmd', '/c', 'echo', 'esc' + 'aped'])", alone=True)
    assert code != 0 and "escaped" not in output


def test_a_limited_process_cannot_use_all_memory(tmp_path):
    code, output = python(tmp_path, "import time; time.sleep(.3); x = bytearray(600 * 2**20); print('got', 'it')", memory_gb=0.25)
    assert "got it" not in output and code != 0


def test_leaving_the_block_ends_the_process(tmp_path):
    with (tmp_path / "o").open("w") as out, Child([sys.executable, "-c", "import time; time.sleep(60)"], out) as child:
        assert child.poll() is None
    assert child.poll() is not None


def test_an_endless_scene_is_stopped_by_the_time_limit(tmp_path):
    result = pipeline.run_worker({"action": "check", "code": LOOP, "shape": "16:9"}, tmp_path, limit=6)
    assert not result["ok"] and "endless loop" in result["error"]


def test_cancel_stops_a_running_scene_quickly(tmp_path):
    cancel = Cancel()
    threading.Timer(1, cancel.cancel).start()
    started = time.monotonic()
    with pytest.raises(Cancelled):
        pipeline.run_worker({"action": "check", "code": LOOP, "shape": "16:9"}, tmp_path, 60, cancel)
    assert time.monotonic() - started < 4


SCENE = '''from clawkit import *
class Video(ClawScene):
    def construct(self):
        self.title("Größe")
        self.show(steps(["one", "two"]), "left")
        self.say("It's x² today"); self.show(formula("a^2"))
'''


def test_lists_visible_words_but_not_formulas_or_places():
    assert [t["text"] for t in list_texts(SCENE)] == ["Größe", "one", "two", "It's x² today"]


def test_replaces_only_the_chosen_words():
    new = replace_texts(SCENE, {0: 'Say "hi"', 3: "ü done"})
    assert [t["text"] for t in list_texts(new)] == ['Say "hi"', "one", "two", "ü done"]
    assert 'self.show(steps(["one", "two"]), "left")' in new and 'self.show(formula("a^2"))' in new


NUMBERS = '''class Video(ClawScene):
    def construct(self):
        g = self.show(graph(lambda x: x, x_label="trips", name="taxi"))
        self.say(f"They cross at {g.x} trips.")
        for stage, line in zip(funnel({"Visit": 10, "Buy": 2}), ["Ten people visit.", "Two of them buy."]):
            self.say(line)
        for n in range(2):
            self.say(f"Number {n}")
        self.talk(ana, "Hi é!")
'''


def test_calculated_captions_can_be_edited():
    said = [{"line": line, "text": text} for line, text in ((4, "They cross at 5 trips."), (6, "Ten people visit."), (6, "Two of them buy."),
                                                            (8, "Number 0"), (8, "Number 1"), (9, "Hi é!"))]
    code = with_finished_words(NUMBERS, said)
    assert [t["text"] for t in list_texts(code)] == ["trips", "taxi", "They cross at 5 trips.", "Visit", "Buy", "Ten people visit.", "Two of them buy.", "Hi é!"]
    changed = replace_texts(code, {2: "Both meet at 5 trips.", 5: "Ten came."})
    assert "self.say('Both meet at 5 trips.')" in changed and "'Ten came.'" in changed and 'f"Number {n}"' in changed
    assert with_finished_words(NUMBERS, []) == NUMBERS


def test_a_model_starts_again_if_the_graphics_memory_is_full(monkeypatch):
    from generator import llm

    tried = []

    def start(self, options):
        tried.append(options)
        if len(tried) < 3:
            raise llm._NoStart("full")
        return self

    monkeypatch.setattr(llm.LocalModel, "_start", start)
    monkeypatch.setattr(llm.time, "sleep", lambda s: None)
    model = llm.LocalModel("januscoder-8b")
    assert model.__enter__() is model and tried == [(), (), ("--device", "none")]


def test_models_take_turns(monkeypatch):
    from generator import room

    class Model:
        def __init__(self, model_id, eyes=False, instructions=None):
            self.id, self.eyes, self.info = model_id, eyes, {"size": 5, "eyes": {"size": 1}}
            self.process = type("P", (), {"poll": lambda s: None})()

        def use(self, instructions):
            self.instructions = instructions

        def __enter__(self):
            log.append(f"+{self.id}")
            return self

        def __exit__(self, *_):
            log.append(f"-{self.id}")

    log = []
    monkeypatch.setattr(room, "LocalModel", Model)
    monkeypatch.setattr(room, "_wait_for_memory", lambda needed: None)
    small, large = room.Room(space=8), room.Room(space=20)
    for r in (small, large):
        log.clear()
        first = r.enter("a")
        assert r.enter("a") is first  # stays loaded
        r.enter("b", eyes=True)
        r.enter("a")
        r.empty()
        assert log == (["+a", "-a", "+b", "-b", "+a", "-a"] if r is small else ["+a", "+b", "-b", "-a"])


def test_a_full_memory_is_explained_and_not_made_worse(monkeypatch):
    from generator import room
    from generator.models import ModelError

    seen = [1, 1, 6]
    monkeypatch.setattr(room, "memory_gb", lambda **_: seen.pop(0) if len(seen) > 1 else seen[0])
    room._wait_for_memory(5 * 2**30, pause=lambda s: None)  # it came back in time
    monkeypatch.setattr(room, "memory_gb", lambda **_: 1)
    with pytest.raises(ModelError, match="Close other programs"):
        room._wait_for_memory(5 * 2**30, pause=lambda s: None)


def test_a_model_that_is_nice_to_have_leaves_memory_for_the_rest(monkeypatch):
    """The 9B needs 5.3 GB for its file. It may only come if everything else on the PC still has room."""
    from generator import room
    from generator.models import ModelError

    class Model:
        def __init__(self, model_id, eyes=False, instructions=None):
            self.eyes, self.info, self.process = eyes, {"size": int(5.3 * 2**30)}, None

        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

    monkeypatch.setattr(room, "LocalModel", Model)
    monkeypatch.setattr(room.time, "sleep", lambda s: None)
    monkeypatch.setattr(room._wait_for_memory, "__defaults__", (lambda s: None, 40, 0.8))
    steps = []
    for free, careful, comes in ((8.5, True, True), (7.5, True, False), (7.5, False, True)):
        monkeypatch.setattr(room, "memory_gb", lambda free=True, now=free: now)
        steps.clear()
        try:
            room.Room(space=6 * 2**30).enter("large", careful=careful, on_load=steps.append)
            assert comes
        except ModelError:
            assert not comes
        assert steps == [True, False]  # the step before is shown again, also if it did not work
