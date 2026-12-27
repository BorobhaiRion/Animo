"""The quick check must see exactly what the finished video shows."""

from pathlib import Path

import pytest
from generator.pipeline import run_worker
from PIL import Image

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


def test_a_check_can_draw_one_picture_for_each_caption(tmp_path):
    code = """from clawkit import *
class Video(ClawScene):
    def construct(self):
        self.title("Two balls")
        a = ball("One", color=RED)
        self.show(a)
        self.say("Here is one ball.")
        self.change(a, ball("Two", color=GREEN))
        self.say("Now it is green.")
"""
    result = run_worker({"action": "check", "stills": True, "code": code, "shape": "9:16"}, tmp_path, 60)
    assert result["ok"] and [text for _, text in result["stills"]] == ["Here is one ball.", "Now it is green."]
    from PIL import Image

    first, second = (Image.open(file).resize((9, 16)).getpixel((4, 7)) for file, _ in result["stills"])
    assert first[0] > first[1] and second[1] > second[0]  # red under the first caption, green under the second


@pytest.mark.parametrize("swap", ["self.show(b)", "self.change(a, b)", "self.play(ReplacementTransform(a, b))", "self.play(FadeOut(a), FadeIn(b))"])
def test_a_caption_leaves_with_its_picture(swap, tmp_path):
    """The next picture must not appear under the sentence about the one before."""
    code = f"""from clawkit import *
class Video(ClawScene):
    def construct(self):
        a, b = ball("", color=RED), ball("", color=GREEN)
        self.show(a)
        self.say("Red.")
        {swap}
        print("CAPTION", self._caption)
        self.say("Green.")
"""
    result = run_worker({"action": "check", "stills": True, "code": code, "shape": "16:9"}, tmp_path, 60)
    assert result["ok"], result["error"]
    assert "CAPTION None" in (tmp_path / "worker.log").read_text("utf-8")
    from PIL import Image

    red, green, _ = Image.open(result["stills"][0][0]).convert("RGB").resize((9, 9)).getpixel((4, 4))
    assert red > green


def test_a_saved_code_file_makes_the_video_again(tmp_path):
    import av
    from render import render, with_header

    code = """from clawkit import *
class Video(ClawScene):
    def construct(self):
        self.title("Me")
        self.show(picture("me"))
        self.say("This is me.")
"""
    Image.new("RGB", (60, 60), "red").save(tmp_path / "photo.png")
    file = tmp_path / "My video.py"
    file.write_text(with_header(code, "Line\none", "9:16", "paper", ["me"]), "utf-8")
    file.with_suffix(".mp4").write_text("the first one")
    made = render(file, "480p", 30, {"me": str(tmp_path / "photo.png")})
    assert made.name == "My video (2).mp4" and file.with_suffix(".mp4").read_text() == "the first one"
    with av.open(str(made)) as film:
        assert film.streams.video[0].height > film.streams.video[0].width
    file.write_text("import os\n" + code, "utf-8")
    with pytest.raises(SystemExit, match="'os' is not allowed"):
        render(file)


def test_a_finished_video_starts_at_once(tmp_path):
    """Its list of contents comes before the pictures, and no picture is lost."""
    import av
    code = "from clawkit import *\n\nclass Video(ClawScene):\n    def construct(self):\n        self.say('Hello.')\n"
    video = Path(run_worker({"action": "render", "code": code, "shape": "16:9", "quality": "480p", "fps": 30}, tmp_path, 90)["video"])
    data, at, parts = video.read_bytes(), 0, []
    while at < len(data):
        size = int.from_bytes(data[at:at + 4])
        parts.append(data[at + 4:at + 8])
        at += size
    assert parts.index(b"moov") < parts.index(b"mdat") and not list(video.parent.glob("*.quick.mp4"))
    with av.open(str(video)) as film:
        assert sum(1 for _ in film.decode(video=0)) == film.streams.video[0].frames > 20
