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
