"""Free: the AI writes the scene itself, and the program helps without deciding anything."""

import re

import pytest

from generator import free, modules, pipeline
from generator.pipeline import load_messages, run_worker

EXAMPLES = re.findall(r"```python\n(.*?)```", (pipeline.PROMPTS / "free/examples.md").read_text("utf-8"), re.S)


def check(body: str, tmp_path, shape: str = "16:9") -> dict:
    lines = "\n".join(f"        {line}" for line in body.strip().splitlines())
    return run_worker({"action": "check", "code": f"from clawkit import *\n\nclass Video(FreeScene):\n    def construct(self):\n{lines}\n", "shape": shape, "seed": 0}, tmp_path, 60)


@pytest.mark.parametrize("number", range(len(EXAMPLES)))
def test_examples_for_the_ai_are_without_faults(number, tmp_path):
    result = run_worker({"action": "check", "code": EXAMPLES[number], "shape": "16:9", "seed": 0}, tmp_path, 60)
    assert result["ok"], result["error"]
    assert not result["issues"] and not free.weak(EXAMPLES[number], result["said"], ["a", "b", "c", "d"])


@pytest.mark.parametrize("shape", ["16:9", "9:16"])
def test_new_things_stay_in_the_picture_and_leaving_is_allowed(shape, tmp_path):
    result = check("""
from_far = draw("dog", height=3).move_to(RIGHT * 20 + UP * 9)
self.play(FadeIn(from_far))
assert from_far.get_right()[0] < 7 and from_far.get_top()[1] < 5, from_far.get_center()
self.play(from_far.animate.shift(DOWN * 30 * 0 + LEFT * 40))
assert from_far.get_right()[0] < -3
""", tmp_path, shape)
    assert result["ok"], result["error"]


def test_every_tool_works_and_ends_where_it_began(tmp_path):
    result = check("""
self.title("Tools")
a, b = draw("red car", height=1.5, name="Car").move_to(LEFT * 4), face(draw("rock", height=1.5), "sad").move_to(RIGHT * 4)
self.play(FadeIn(ground("sand")), FadeIn(a), FadeIn(b))
before = a.get_center()
self.say("Everything moves.")
self.play(waves(a, b, color=RED), stream(b, a, "droplet"))
self.play(shake(a), hop(b))
assert np.allclose(a.get_center(), before, atol=1e-3), (a.get_center(), before)
self.play(grow(a, 1.3), paint(b, "blue"))
face(b, "happy")
self.shout(b, "Hello!")
self.play(b.animate.shift(UP))
self.say("And it leaves.")
many = crowd("microbe", 9, inside=a)
assert many.width <= a.width and len(many) == 9
self.play(FadeIn(many))
self.wipe(a)
assert a in self.mobjects and b not in self.mobjects
""", tmp_path)
    assert result["ok"], result["error"]
    assert [s["kind"] for s in result["said"]] == ["title", "say", "talk", "say"]


def test_a_drawing_that_hides_another_is_reported(tmp_path):
    two = 'a, b = draw("dog"), draw("house")\nself.play(FadeIn(a), FadeIn(b{}))\nself.play(shake(a))'
    assert any("hides" in i["message"] for i in check(two.format(""), tmp_path)["issues"])
    assert not any("hides" in i["message"] for i in check(two.format(".move_to(RIGHT * 4)"), tmp_path)["issues"])


def test_plain_shapes_and_standing_still_are_reported():
    code = 'self.say("a")\nself.play(FadeIn(Circle()))\nself.say("b")\nself.play(FadeIn(Square()))\n'
    assert [i["kind"] for i in free.weak(code, [], ["a", "b"])] == ["picture", "static", "words"]
    assert free.weak('self.say("a")\nself.play(waves(draw("dog"), b))', [{"kind": "say", "text": "a"}], ["a"]) == []


class _Model:
    def __init__(self, replies):
        self.replies, self.asked = list(replies), []

    def chat(self, messages, **_):
        self.asked.append(messages[-1]["content"])
        return pipeline_reply(self.replies.pop(0))


def pipeline_reply(text):
    from generator.llm import Reply
    return Reply(text, 1.0, 1, 1, True)


class _Team:
    writer = helper = "x"

    def __init__(self, *replies):
        self.model = _Model(replies)

    def coder(self, _):
        return self.model

    def director(self, *_):
        return self.model


SCENE = modules.Scene("Dogs", "a dog", [{"say": "A dog runs.", "shows": "a dog"}])
GOOD = '```python\nfrom clawkit import *\n\nclass Video(FreeScene):\n    def construct(self):\n        dog = draw("dog")\n        self.play(FadeIn(dog))\n        self.say("A dog runs.")\n        self.play(dog.animate.shift(RIGHT * 3))\n        self.wait(2)\n```'


def test_a_mistake_is_told_to_the_ai_and_the_better_version_stays(tmp_path):
    team = _Team("</think>" + GOOD.replace("draw(", "paint_me("), GOOD)
    result = free.make_video(team, "Show a dog", tmp_path, scene=SCENE, render=False)
    assert [a.ok for a in result.attempts] == [False, True] and result.best == 1
    assert "paint_me" in team.model.asked[1]


def test_without_a_version_that_works_there_is_no_video(tmp_path):
    with pytest.raises(ValueError):
        free.make_video(_Team(*["```python\nimport os\n```"] * 4), "Show a dog", tmp_path, scene=SCENE, render=False)


def test_the_ai_hears_how_much_space_there_is():
    for shape, wide in (("16:9", "6.6"), ("9:16", "3.5")):
        text = load_messages("free", shape)[0]["content"]
        assert f"x = -{wide} to {wide}" in text and "{" not in text.replace("{x}", "").split("SPACE")[1].split("RULES")[0]


# -- in the app ------------------------------------------------------------------------------------------------------------

@pytest.fixture
def studio(tmp_path, monkeypatch):
    from generator import studio as app

    monkeypatch.setattr(app.files, "documents_folder", lambda: tmp_path / "Documents")  # never the real one
    made = app.Studio(tmp_path / "home")
    monkeypatch.setattr(app.Studio, "_need_model", lambda self: None)
    monkeypatch.setattr(app.Studio, "_has_helper", staticmethod(lambda: True))
    monkeypatch.setattr(app.Studio, "_read_idea", lambda *a: None)
    return made


def _wait(studio, project):
    import time
    for _ in range(200):
        version = studio.project(project)["versions"][-1]
        if version["status"] not in ("waiting", "working"):
            return version
        time.sleep(0.05)
    raise AssertionError("it never finished")


def test_the_sentences_can_be_changed_before_a_free_video_is_made(studio, monkeypatch):
    from generator import studio as app
    told = []
    monkeypatch.setattr(app.free, "story", lambda *a, **k: modules.Scene("Dogs", "a dog", [{"say": "A dog.", "shows": "it sits"}, {"say": "It runs.", "shows": "it runs"}]))
    monkeypatch.setattr(app.free, "make_video", lambda *a, scene, **k: told.append(scene) or (_ for _ in ()).throw(ValueError("no")))
    monkeypatch.setattr(app.Studio, "_write_with_team", lambda self, project, version, *a: version.update(status="failed", message="stop") or True)
    project = studio.create("Show a dog", mode="free", check_plan=True)
    version = _wait(studio, project)
    assert (version["status"], version["plan"]) == ("plan", ["A dog.", "It runs."])
    studio.continue_plan(project, version["id"], ["A big dog.", "It runs."])
    version = _wait(studio, project)
    assert told[0].modules == [{"shows": "it sits", "say": "A big dog."}, {"shows": "it runs", "say": "It runs."}]
    assert version["mode"] == "thorough", "if the AI's code does not work, there is still the other way"


def test_a_free_video_is_changed_as_a_free_video(monkeypatch, tmp_path):
    monkeypatch.setattr(pipeline, "run_worker", lambda *a, **k: {"ok": True, "issues": [], "said": [], "duration": 9, "seconds": 1})
    model = _Model([GOOD])
    model.id = "x"
    pipeline.make_video(model, "Show a dog", tmp_path, "free", previous="class Video(FreeScene): pass", change="make it red", render=False)
    assert "make it red" in model.asked[0]


def test_code_that_was_cut_off_keeps_its_complete_part():
    whole = "class Video(FreeScene):\n    def construct(self):\n        a = draw('dog')\n"
    assert free.rescue(whole + "        self.play(FadeIn(a), shake(") == whole


def test_only_the_instruction_that_fails_is_left_out():
    code = "class Video(FreeScene):\n    def construct(self):\n        a = draw('dog')\n        self.play(\n            wrong(a))\n        self.say('x')\n"
    assert free.without(code, 5) == "class Video(FreeScene):\n    def construct(self):\n        a = draw('dog')\n        pass\n        self.say('x')\n"
    assert free.without(code, 3) is None and free.without(code, 6) is None and free.without("x = (", 1) is None


def test_what_changes_or_visits_somebody_stands_in_the_right_place(tmp_path):
    result = check("""
a, b = draw("soap", height=1.5).move_to(LEFT * 4), draw("oil drop", height=1.5).move_to(RIGHT * 3)
wall = draw("wall", height=3)
assert len(wall[0]) > 15
self.play(FadeIn(a), FadeIn(b))
self.say("One goes to the other.")
self.play(a.animate.move_to(b.get_center()))
assert a.get_right()[0] < b.get_center()[0]
here = a.get_center()
self.play(Transform(a, draw("bubble", height=1)))
assert np.linalg.norm(a.get_center() - here) < 0.2 and a.claw_drawn == "bubble", a.get_center()
self.say("And everybody lives.")
self.play(a.animate.shift(UP))
""", tmp_path)
    assert result["ok"], result["error"]
    assert not result["issues"], result["issues"]


def test_words_with_two_meanings_get_the_right_drawing():
    code = 'a = draw("plate", height=2)\nb = crowd("cell", 3)'
    assert '"rock slab"' in free.right_words(code, "What happens in an earthquake?") and free.right_words(code, "Dinner is ready") == code


def test_the_small_ones_inside_go_along_and_unknown_things_are_words(tmp_path):
    result = check("""
a = draw("chameleon", height=2.5).move_to(LEFT * 3)
dots = crowd("dot", 8, inside=a, color=RED)
self.play(FadeIn(a), FadeIn(dots))
self.play(a.animate.shift(RIGHT * 5))
assert abs(dots.get_center()[0] - 2) < 0.4, dots.get_center()
word = draw("fault", height=0.4, color=ORANGE)
assert word.height > 0.25 and draw("water").height > 1.9 and draw("bowl").claw_drawn == "bowl"
self.play(FadeIn(word))
""", tmp_path)
    assert result["ok"], result["error"]


def test_saving_waits_while_somebody_reads_the_file(tmp_path):
    import threading
    import time

    from generator.studio import _write

    file = tmp_path / "project.json"
    _write(file, {"a": 1})
    reader = file.open()
    threading.Thread(target=lambda: (time.sleep(0.3), reader.close())).start()
    _write(file, {"a": 2})
    assert '"a": 2' in file.read_text("utf-8")


def test_a_triangle_may_have_a_width_and_unknown_crowds_are_dots(tmp_path):
    result = check("""
teeth = VGroup(*(Triangle(0.3, 0.5, color=RED).move_to(x * RIGHT) for x in range(-2, 3)))
assert abs(teeth[0].width - 0.3) < 0.01 and Triangle().width > 1
cells = crowd("chromatophore", 12, height=0.4)
assert cells[0].width < 0.45
self.play(FadeIn(teeth), FadeIn(cells))
""", tmp_path)
    assert result["ok"], result["error"]


def test_the_same_mistake_twice_leads_to_a_new_start_that_avoids_it(tmp_path):
    bad = GOOD.replace('draw("dog")', "nothing_here")
    team = _Team(bad, bad, GOOD)
    assert free.make_video(team, "Show a dog", tmp_path, scene=SCENE, render=False).best == 2
    assert "Avoid this mistake" in team.model.asked[2] and "nothing_here" in team.model.asked[2]
