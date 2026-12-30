"""The brain and the modules around it."""

from types import SimpleNamespace

import pytest
from generator import brain, team, worlds
from generator.planner import Storyboard

PLAN = Storyboard("A plan", [], [])


def crew(**more):
    return SimpleNamespace(**{"free": False, "flat": False, "must": (), "whom": "", "level": "", "learned": None, "missed": lambda board: [], **more})


class Fake(brain.Module):
    def __init__(self, name, mark, made=None, work=1):
        self.name, self.mark, self.made, self.needs_time, self.asked = name, mark, made, work, 0

    def fits(self, question, team):
        return self.mark

    def make(self, question, team):
        self.asked += 1
        if isinstance(self.made, Exception):
            raise self.made
        return self.made


@pytest.fixture(autouse=True)
def can_draw(monkeypatch):
    monkeypatch.setattr(worlds, "works", lambda: True)


def names(prompt, team=None, **question):
    return [m.name for mark, m in brain.rank(brain.Question(prompt, **question), team or crew()) if mark]


def test_the_best_module_for_a_question_comes_first():
    assert names("How does a volcano erupt?") == ["3D world", "ready-made explanation", "stage"]
    assert names("What is a black hole?") == ["3D world", "stage"]
    assert names("How does a lock work?") == ["3D world", "ready-made explanation", "stage"]  # there is a 3D model of a lock
    assert names("How does a zip work?") == ["ready-made explanation", "stage"]
    assert names("Show a red car and a blue car") == ["stage"]


def test_whoever_wants_something_exact_gets_the_stage():
    question = "How does a volcano erupt?"
    assert names(question, extra="\nUse exactly these steps") == names(question, pictures=[{"name": "me"}]) == names(question, ask_again=False) == names(question, crew(free=True)) == ["stage"]
    assert names(question, crew(flat=True)) == ["ready-made explanation", "stage"]


def test_the_brain_goes_on_until_a_plan_is_good_enough(monkeypatch):
    says_no, stops, incomplete, good = Fake("no", 9), Fake("stops", 8, RuntimeError("out of memory")), Fake("incomplete", 7, Storyboard("Without the Moon", [], [])), Fake("good", 5, PLAN)
    never = Fake("never", 1, PLAN)
    monkeypatch.setattr(brain, "MODULES", (never, good, incomplete, stops, says_no, Fake("cannot", 0, PLAN)))
    made, decision = brain.decide(brain.Question("?"), crew(missed=lambda board: ["moon"] if board.title == "Without the Moon" else []))
    assert made is PLAN and decision.chosen == "good" and never.asked == 0
    assert [(t["module"], t["result"]) for t in decision.tried] == [("no", "it cannot show the answer"), ("stops", "it stopped: out of memory"), ("incomplete", "without moon"), ("good", "done")]


def test_less_work_for_the_ai_wins_if_two_fit_equally_well(monkeypatch):
    monkeypatch.setattr(brain, "MODULES", (Fake("slow", 5, PLAN, 3), Fake("quick", 5, PLAN, 1)))
    assert brain.decide(brain.Question("?"), crew())[1].chosen == "quick"


def test_the_last_one_reports_what_went_wrong(monkeypatch):
    monkeypatch.setattr(brain, "MODULES", (Fake("only", 5, RuntimeError("the AI stopped")),))
    with pytest.raises(RuntimeError, match="the AI stopped"):
        brain.decide(brain.Question("?"), crew())


def test_a_second_idea_comes_from_another_module():
    assert names("How does a volcano erupt?", avoid="3D world") == ["ready-made explanation", "stage"]
    assert names("Show a red car", avoid="stage") == ["stage"]  # nobody else can


def test_the_team_remembers_who_made_the_plan(monkeypatch):
    monkeypatch.setattr(brain, "MODULES", (Fake("quick", 5, PLAN),))
    people = team.Team(None, "")
    assert people.plan("Why?", "16:9", 20, 0, None) is PLAN and people.decision.chosen == "quick"


def test_the_way_people_chose_comes_first_and_something_is_always_left():
    assert brain.ways("thorough", "learn", "new", True) == ["team", "fast"] and brain.ways("best", "learn", "retry", True) == ["team", "fast"]
    assert brain.ways("free", "fun", "new", True) == ["free", "cartoon", "team", "fast"] and brain.ways("fast", "learn", "new", True) == ["fast"]
    assert brain.ways("fast", "fun", "new", True) == ["cartoon", "fast"]
    assert brain.ways("free", "learn", "new", False) == brain.ways("thorough", "fun", "change", True) == ["fast"]


def test_every_part_really_exists():
    for part in brain.PARTS:
        assert (worlds.ROOT / part.where).exists() or (worlds.ROOT / "engine" / part.where).exists(), part.where
    assert {"way", "writer", "creator", "checker", "sound", "memory", "reader"} == {p.role for p in brain.PARTS}
