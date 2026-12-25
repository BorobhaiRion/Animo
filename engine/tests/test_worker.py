"""The quick check must see exactly what the finished video shows."""

import pytest
from generator.pipeline import run_worker

LONG = "This sentence is far too long to fit on the screen in one single line at this size"
PLAIN = f'''from manim import *
class Video(Scene):
    def construct(self):
        self.play(FadeIn(Text("{LONG}", font_size=40)))
        self.wait(4)
'''


@pytest.mark.parametrize("action", ["check", "render"])
def test_long_text_is_measured_in_full(action, tmp_path):
    result = run_worker({"action": action, "code": PLAIN, "shape": "16:9", "quality": "480p", "fps": 15}, tmp_path, 60)
    assert result["ok"] and "off" in [i["kind"] for i in result["issues"]]


def test_check_and_render_see_the_same_problems(tmp_path):
    """Both may use one folder, so nothing the check caches may be wrong."""
    job = {"code": PLAIN, "shape": "9:16", "quality": "480p", "fps": 15}
    first = run_worker({**job, "action": "check"}, tmp_path, 60)
    second = run_worker({**job, "action": "render"}, tmp_path, 60)
    assert [i["message"] for i in first["issues"]] == [i["message"] for i in second["issues"]] != []
    assert __import__("pathlib").Path(second["video"]).with_suffix(".jpg").stat().st_size > 1000  # a still for lists


def test_reports_the_finished_sentences(tmp_path):
    code = '''from clawkit import *
class Video(ClawScene):
    def construct(self):
        self.title("Dice")
        grid = self.show(outcomes([1, 2, 3], [1, 2, 3], hit=4))
        self.say(f"The chance is {grid.chance}.")
'''
    result = run_worker({"action": "check", "code": code, "shape": "16:9"}, tmp_path, 60)
    assert result["ok"] and result["issues"] == [] and [(s["line"], s["kind"], s["text"]) for s in result["said"]] == [
        (4, "title", "Dice"), (6, "say", "The chance is 1/3.")]
