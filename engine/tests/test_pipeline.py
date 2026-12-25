"""The repair loop, tested with a scripted model and a scripted worker."""

import json

import pytest
from generator import pipeline
from generator.llm import Reply


class FakeModel:
    id = "fake"

    def __init__(self, *replies):
        self.replies, self.seen = list(replies), []

    def chat(self, messages, **_):
        self.seen.append(messages)
        return Reply(self.replies.pop(0), 1.0, 10, 20, True)


def code(name):
    return f"```python\nfrom clawkit import *\n# {name}\n```"


@pytest.fixture
def worker(monkeypatch):
    checks = {}

    def run(job, work, limit, cancel=None):
        if job["action"] == "render":
            return {"ok": True, "video": "video.mp4", "seconds": 1, "code": job["code"]}
        return {"seconds": 1, "duration": 10, **next(v for k, v in checks.items() if k in job["code"])}

    monkeypatch.setattr(pipeline, "run_worker", run)
    return checks


OVERLAP = {"kind": "overlap", "message": 'The texts "a" and "b" overlap.', "time": 2, "line": 7}
TINY = {"kind": "tiny", "message": 'The text "a" is too small to read.', "time": 2, "line": 7}


def test_stops_when_the_scene_is_clean(worker, tmp_path):
    worker["good"] = {"ok": True, "issues": []}
    result = pipeline.make_video(FakeModel(code("good")), "x", tmp_path)
    assert len(result.attempts) == 1 and result.video


def test_repairs_get_the_exact_problem(worker, tmp_path):
    worker["bad"] = {"ok": True, "issues": [OVERLAP]}
    worker["good"] = {"ok": True, "issues": []}
    model = FakeModel(code("bad"), code("good"))
    result = pipeline.make_video(model, "x", tmp_path)
    assert result.best == 1
    assert 'line 7, at 2s: The texts "a" and "b" overlap.' in model.seen[1][-1]["content"]


def test_keeps_the_best_version_when_repairs_make_it_worse(worker, tmp_path):
    worker["small"] = {"ok": True, "issues": [TINY]}
    worker["worse"] = {"ok": True, "issues": [OVERLAP, TINY]}
    worker["broken"] = {"ok": False, "error": "Line 3: NameError: x"}
    model = FakeModel(code("small"), code("worse"), code("broken"), code("worse"))
    result = pipeline.make_video(model, "x", tmp_path)
    assert result.best == 0 and len(result.attempts) == 4
    assert all("# small" in messages[-2]["content"] for messages in model.seen[1:])


PLAN = '{"title": "Tea", "steps": [{"do": "steps", "items": ["Boil", "Pour"]}]}'


def test_a_simple_version_replaces_a_scene_that_never_runs(worker, tmp_path):
    worker["broken"] = {"ok": False, "error": "Line 3: NameError: x"}
    worker["PlanScene"] = {"ok": True, "issues": []}
    model = FakeModel(*[code("broken")] * 4, PLAN)
    result = pipeline.make_video(model, "tea", tmp_path)
    assert result.video and result.attempts[result.best].simple and "JSON" in model.seen[-1][0]["content"]


@pytest.mark.parametrize("last", [PLAN, '{"title": "Tea", "ste'])
def test_no_video_when_nothing_runs(worker, tmp_path, last):
    worker["broken"] = worker["PlanScene"] = {"ok": False, "error": "Line 3: NameError: x"}
    result = pipeline.make_video(FakeModel(*[code("broken")] * 4, last), "x", tmp_path)
    assert result.video is None and len(result.attempts) == 5
    assert json.loads((tmp_path / "result.json").read_text("utf-8"))["attempts"][0]["cost"] == 1000


def test_the_simple_plan_allows_only_steps_that_exist():
    from clawkit.plan import PlanScene

    def steps(prompt):
        return {s["properties"]["do"]["const"] for s in pipeline.safe_schema(prompt)["properties"]["steps"]["items"]["anyOf"]}
    assert all(hasattr(PlanScene, f"do_{name}") for name in steps("Rent 50, food 20"))
    assert steps("Rent 50, food 20") - steps("The water cycle in 4 steps") == {"bars", "pie"}  # no invented numbers


def test_two_guesses_for_a_missing_name_are_the_same_mistake():
    kind = pipeline._kind
    assert kind("Line 3: a\nAttributeError: Box object has no attribute 'text'") == kind("Line 9: b\nAttributeError: Box object has no attribute 'content'")
    assert kind("Line 3: a\nNameError: name 'a' is not defined") != kind("Line 3: a\nNameError: name 'b' is not defined")


def test_extracts_code_from_messy_replies():
    assert pipeline.extract_code("Sure!\n```python\nfrom manim import *\nx=1\n```\nEnjoy", "plain") == "from manim import *\nx=1\n"
    assert pipeline.extract_code("```python\nfrom manim import *\ncut off", "plain").endswith("cut off\n")
    assert "from clawkit import *" in pipeline.extract_code("```python\nx=1\n```", "kit")
    assert "PlanScene" in pipeline.extract_code('{"title": "a", "steps": []}', "plan")


@pytest.mark.parametrize("method", pipeline.METHODS)
def test_prompts_load_with_three_examples(method):
    messages = pipeline.load_messages(method, "9:16")
    assert [m["role"] for m in messages] == ["system", *["user", "assistant"] * 3]
    assert "{width}" not in messages[0]["content"]


def test_starts_over_when_a_repair_changes_nothing(worker, tmp_path):
    worker["broken"] = {"ok": False, "error": "Line 3: y = sin(x)\nNameError: name 'sin' is not defined"}
    worker["good"] = {"ok": True, "issues": []}
    model = FakeModel(code("broken"), code("broken"), code("good"))
    result = pipeline.make_video(model, "x", tmp_path)
    assert "Write np.sin instead of sin." in model.seen[1][-1]["content"]
    assert model.seen[2] == model.seen[0] and result.best == 2


def test_editing_sends_the_old_scene_and_the_request(worker, tmp_path):
    worker["good"] = {"ok": True, "issues": []}
    model = FakeModel(code("good"))
    pipeline.make_video(model, "x", tmp_path, previous="OLD CODE\n", change="make it red")
    assert "OLD CODE" in model.seen[0][-2]["content"] and "make it red" in model.seen[0][-1]["content"]


def test_plan_lines_appear_only_when_complete():
    assert pipeline.plan_lines("```python\n# 1. First idea\n# 2. Sec") == ["First idea"]


def test_the_model_learns_the_names_of_pictures_but_not_the_files(worker, tmp_path):
    worker["good"] = {"ok": True, "issues": []}
    model = FakeModel(code('good "me" "logo"'))
    pipeline.make_video(model, "me waving", tmp_path, pictures=[{"name": "me", "use": "head", "path": tmp_path / "secret-folder/me.png"},
                                                                {"name": "logo", "use": "picture", "path": tmp_path / "logo.png"}])
    text = json.dumps(model.seen[0])
    assert 'stick_figure(\\"me\\")' in text and 'picture(\\"logo\\")' in text and "secret-folder" not in text
    assert "stick_figure" in model.seen[0][-2]["content"]  # the example closest to the request shows a person


def test_a_repair_may_not_change_the_topic_or_drop_the_picture(worker, tmp_path):
    worker["Tom"] = worker["Moon"] = {"ok": True, "issues": []}
    model = FakeModel(code('"Moving figure" "Tom"'), code('"The Moon" stick_figure("ME")'))
    result = pipeline.make_video(model, "me explaining the phases of the Moon", tmp_path, pictures=[{"name": "me", "use": "head", "path": "me.png"}])
    assert result.best == 1 and result.attempts[1].cost == 0
    assert [i["kind"] for i in result.attempts[0].issues] == ["topic", "picture"]
    assert "must be about this: me explaining the phases of the Moon" in model.seen[1][-1]["content"]
