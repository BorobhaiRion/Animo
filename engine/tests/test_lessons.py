"""What the app learns from an opinion: wrong pictures stay away, liked plans become examples, and everything can be forgotten."""

import json
from dataclasses import asdict

import pytest
from clawkit.works import _picture
from generator import director, lessons, mechanism, planner
from generator.planner import Storyboard

ROW = {"kind": "show", "part": "way", "with": {"names": ["Garden beds", "Class duty"], "draws": ["seedling", "school bus"], "travels": False, "link": False}}


def step(say="It happens.", chart=None, **things):
    return {"new": [{"name": n, "draw": d, "at": "middle", "size": "medium", "words": "", "count": 1} for n, d in things.items()], "chart": chart, "say": say, "happens": []}


def test_a_wrong_picture_in_a_row_becomes_a_name():
    board = Storyboard("Garden", [step(chart=ROW)])
    assert lessons.pictures(asdict(board)) == ["Garden beds", "Class duty"]
    learned = lessons.lesson("our garden", asdict(board), False, ["Class duty"])
    now, _ = lessons.without(board, learned["wrong"])
    assert now.steps[0]["chart"]["with"]["draws"] == ["seedling", "-"] and ROW["with"]["draws"][1] == "school bus"
    assert _picture("-", "school bus", 1) is None  # not even by its name
    assert lessons.pictures(asdict(now)) == ["Garden beds"]


def test_a_wrong_picture_on_the_stage_becomes_a_card():
    board = Storyboard("Trip", [step(bus="school bus", duty="school bus", dog="dog")])
    now, cards = lessons.without(board, [("duty", lessons.drawing_for("school bus"))])
    assert [n["draw"] for n in now.steps[0]["new"]] == ["school bus", "school bus (not this)", "dog"] and cards == {"school bus (not this)"}
    assert "s.card('Duty')" in director.Scene(now, cards=cards).code()
    assert lessons.without(now, [])[1] == cards  # it stays a card when the plan is used again


@pytest.mark.parametrize("chart, name", [
    ({"kind": "loop", "places": [{"name": "Pump", "draw": "heart", "sends": "water"}]}, "Pump"),
    ({"kind": "pressure", "left": {"name": "Room", "draw": "house", "push": "few"}, "right": {"name": "Sky", "draw": "cloud", "push": "many"}, "wall": "door", "open": False}, "Sky"),
    ({"kind": "show", "part": "barrier", "with": {"source": "Sun", "source_draw": "sun", "target": "Skin", "target_draw": "hand", "wall": "Cream", "wall_draw": "bottle", "what": "rays", "steps": []}}, "Skin"),
    ({"kind": "show", "part": "forces", "with": {"name": "Boat", "draw": "sailboat", "one": "Water", "other": "Weight"}}, "Boat")])
def test_every_kind_of_chart_can_lose_a_picture(chart, name):
    board = Storyboard("Title", [step(chart=chart)])
    assert name in lessons.pictures(asdict(board))
    now, _ = lessons.without(board, lessons.lesson("why", asdict(board), False, [name])["wrong"])
    assert name not in lessons.pictures(asdict(now))


class Model:
    def __init__(self, answer):
        self.answer, self.heard = answer, []

    def chat(self, messages, **_):
        self.heard = messages
        return type("R", (), {"text": json.dumps(self.answer), "seconds": 1})()


def test_a_liked_plan_is_told_for_a_similar_idea(tmp_path):
    plan = {"facts": ["Ice floats."], "picture": "Ice on water in a glass", "title": "Ice", "steps": [{"new": [{"name": "ice", "draw": "ice"}], "say": "Ice floats on water."}] * 3}
    board = planner.plan(Model(plan), "Show ice cubes that float in a glass")
    memory = lessons.Lessons(tmp_path / "lessons.json")
    memory.put("a-v1", lessons.lesson("Show ice cubes that float in a glass", asdict(board), True, []))
    assert memory.example("Show the planets", form=False) == [] and memory.example("Show ice cubes that melt in a glass", form=True) == []
    liked = memory.example("Show ice cubes that melt in a glass", form=False)
    planner.plan(model := Model(plan), "Show ice cubes that melt in a glass", liked=liked)
    assert model.heard[-3]["content"] == "Show ice cubes that float in a glass" and len(model.heard) == len(planner.START) + 5


def test_a_liked_form_is_told_too(tmp_path):
    form = {"facts": ["Warm air rises."], "see": "air in a circle", "part": "loop", "title": "Heat", "intro": "Air goes round.",
            "places": [{"name": "Heater", "draw": "fire", "does": "The heater warms the air.", "sends": "warm air"}, {"name": "Window", "draw": "window", "does": "The window cools it.", "sends": "cold air"}]}
    board = mechanism.plan(Model(form), "How does a heater warm a room?")
    cast = director.cast(board)
    assert cast.form["part"] == "loop"  # it is still there when the video is finished
    memory = lessons.Lessons(tmp_path / "lessons.json")
    memory.put("a-v1", lessons.lesson("How does a heater warm a room?", asdict(cast), True, []))
    liked = memory.example("How does a small heater warm a big room?", form=True)
    mechanism.plan(model := Model(form), "How does a small heater warm a big room?", liked=liked)
    assert model.heard[-3]["content"] == "How does a heater warm a room?"


def test_a_new_opinion_replaces_the_old_one_and_all_can_be_forgotten(tmp_path):
    memory = lessons.Lessons(tmp_path / "lessons.json")
    memory.put("a-v1", {"question": "x", "wrong": [("Bat", "bat")]})
    memory.put("a-v1", {"question": "x", "answer": {}, "form": {"part": "way"}})
    assert memory.count() == {"liked": 1, "wrong": 0}
    memory.put("a-v1", None)
    assert memory.count() == {"liked": 0, "wrong": 0}
    memory.put("a-v1", {"question": "x", "wrong": [("Bat", "bat")]})
    memory.forget()
    assert memory.wrong() == []
    (tmp_path / "lessons.json").write_text("{broken", "utf-8")
    assert memory.wrong() == []


def test_reasons_are_told_to_the_planner():
    said = lessons.told("Why is the sky blue?", {"good": False, "wrong": [], "reasons": ["dull"], "text": "show the sun"})
    assert said.startswith("Why is the sky blue?\n") and "boring" in said and "show the sun" in said
    assert lessons.told("Why?", {"good": True, "wrong": [], "reasons": [], "text": ""}) == "Why?" == lessons.told("Why?", None)
