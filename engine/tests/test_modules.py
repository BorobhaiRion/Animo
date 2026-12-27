"""From the request to the modules: a strict brief, questions if something is unclear, and one checked module after the other."""

import json

import pytest
from generator import modules, planner, reader
from generator.reader import Brief

CLEAR = {"wants": "Show two dogs.", "kind": "story", "must_show": ["two dogs"], "avoid": [], "for_whom": "everybody", "other_meanings": [], "missing": [], "questions": []}
QUESTION = {"question": "Which bank?", "answers": ["The river", "The money", "The money"]}


class Model:
    def __init__(self, *answers):
        self.answers, self.asked = list(answers), []

    def chat(self, messages, **_):
        self.asked.append(messages)
        answer = self.answers.pop(0)
        return type("R", (), {"text": answer if isinstance(answer, str) else json.dumps(answer), "seconds": 1.0, "tokens": 9})()


def test_a_question_is_only_asked_if_something_is_unclear():
    unclear = {**CLEAR, "other_meanings": ["river bank", "money bank"], "questions": [QUESTION]}
    assert reader.read(Model(unclear), "Explain banks").questions == [{"question": "Which bank?", "answers": ["The river", "The money"]}]
    assert reader.read(Model({**CLEAR, "questions": [QUESTION]}), "How does a river bank form?").questions == []  # curious, but nothing is unclear
    assert reader.read(Model({**CLEAR, "missing": ["the numbers"], "questions": [QUESTION]}), "My sales as a chart").questions
    answered = Model(unclear)
    assert reader.read(answered, "Explain banks", [{"question": "Which bank?", "answer": "The river"}]).questions == []  # never twice
    assert "Which bank? The river" in answered.asked[0][-1]["content"]


@pytest.mark.parametrize("prompt, word", [("compare them", "them"), ("Explain how it works", "it"), ("make a nice video please", "video be about")])
def test_a_request_without_a_subject_is_not_left_to_the_model(prompt, word):
    questions = reader.read(Model(), prompt).questions
    assert len(questions) == 1 and word in questions[0]["question"] and questions[0]["answers"] == []


def test_answers_have_to_say_something():
    unclear = {**CLEAR, "missing": ["numbers"], "questions": [{"question": "Which numbers?", "answers": ["Provide the specific numbers", "Made-up numbers", "The green frog", "Other"]}]}
    assert reader.read(Model(unclear), "My sales as a chart").questions[0]["answers"] == ["Made-up numbers"]
    assert reader.read(Model(CLEAR), "How do frogs jump?").questions == []


def test_no_number_of_the_user_gets_lost():
    brief = reader.read(Model({**CLEAR, "must_show": ["savings of 200 dollars"]}), "200 dollars at 5% for 3 years")
    assert brief.must_show == ["savings of 200 dollars", "the number 5%", "the number 3"]
    assert reader.read(Model('{"wants": "cut off'), "x") is None


@pytest.mark.parametrize("must, plan, lost", [
    (["red ball", "3 stones"], "A red ball rolls over 3 stones", []), (["red ball", "3 stones"], "A red ball rolls over 4 stones", ["3 stones"]), (["3 stones"], "It rolls over three stones", []),
    (["a green frog", "a pond"], "A frog jumps, green and small", ["a pond"]), (["eine Wolke", "ein Berg", "das Meer"], "A cloud above a mountain", [])])  # German words, and the scene is described in English
def test_the_plan_is_compared_with_the_brief(must, plan, lost):
    assert modules.forgotten(Brief("x", must_show=must), plan) == lost


def _scene(*shows):
    return {"facts": ["Fact."], "picture": "Two dogs play in a garden.", "title": "Dogs", "modules": [{"shows": s, "say": "Look at this."} for s in shows]}


def test_a_scene_that_forgets_something_is_written_again():
    model = Model(_scene("A cat sits.", "It sleeps here.", "It wakes up now."), _scene("Two dogs run.", "They play a lot.", "They sleep now."))
    scene = modules.plan(model, Brief("Show two dogs.", must_show=["two dogs"], avoid=["cats"], for_whom="children"), "two dogs")
    assert scene.modules[0]["shows"] == "Two dogs run." and "two dogs" in model.asked[1][-1]["content"]
    said = model.asked[0][-1]["content"]
    assert "Must be shown: two dogs" in said and "Avoid: cats" in said and "children" in said
    stubborn = Model(_scene("A cat sits.", "It sleeps here.", "It wakes up now."), "broken")  # better than nothing
    assert modules.plan(stubborn, Brief("Show two dogs.", must_show=["two dogs"]), "two dogs").title == "Dogs"
    assert modules.plan(Model("broken"), Brief("x"), "x") is None


def _step(*new, does=()):
    return {"new": [{"name": n, "draw": n, "at": "left", "size": "medium"} for n in new], "say": "Something else.", "happens": [dict(zip(("who", "does", "to"), d)) for d in does]}


def test_each_module_knows_the_stage_and_mistakes_are_built_again():
    scene = modules.Scene("Dogs", "A picture of dogs", [{"shows": "A dog", "say": "One."}, {"shows": "It gets a ball", "say": "Two."}])
    model = Model(_step("dog", does=[("dog", "glows")]), _step("dog", does=[("cat", "flows", "dog")]), _step("ball", does=[("ball", "moves", "dog")]))
    seen = []
    board = modules.build(model, scene, on_module=lambda *n: seen.append(n))
    assert board.lines() == ["One.", "Two."] and [n["name"] for n in board.steps[1]["new"]] == ["ball"] and seen == [(1, 2), (2, 2)]
    assert "On the stage: nothing yet" in model.asked[0][-1]["content"] and "On the stage: dog (dog)" in model.asked[1][-1]["content"]
    again = model.asked[2][-1]["content"]
    assert '"cat" is not on the stage' in again and "dog is on the stage already" in again
    assert modules.build(Model("broken", "broken"), scene) is None


def test_the_better_try_stays_if_both_have_mistakes():
    scene = modules.Scene("Dogs", "x", [{"shows": "A dog", "say": "One."}])
    board = modules.build(Model(_step("dog", does=[("cat", "glows"), ("bird", "glows")]), _step("dog", does=[("cat", "glows")])), scene)
    assert len(board.steps[0]["happens"]) == 1


def test_the_examples_are_right():
    """The models copy them, so they must not contain what the program calls a mistake."""
    for entry in [*planner.LIBRARY, *planner.EXAMPLES]:
        there = {}
        for step in map(planner._complete, entry["answer"]["steps"]):
            assert modules.mistakes(step, there) == [], entry["question"]
            assert "{" not in modules.in_words(step) and len(modules.in_words(step)) > 10
            modules._after(there, step)
    for example in reader._EXAMPLES:
        assert set(example["answer"]) == set(reader._FIELDS) and bool(example["answer"]["questions"]) == bool(example["answer"]["other_meanings"] or example["answer"]["missing"])
