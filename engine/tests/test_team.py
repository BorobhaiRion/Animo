"""Planner, artist and checker, with a stand-in for the models. The scenes themselves are really tested."""

import copy
import json

import pytest
from clawkit_words import is_known
from generator import director, planner, reviewer, team
from generator.pipeline import run_worker
from generator.planner import Storyboard


def thing(name, draw, at="middle", **more):
    return {"name": name, "draw": draw, "at": at, "size": "medium", "words": "", "count": 1, **more}


def does(who, what, to="", thing=""):
    return {"who": who, "does": what, "to": to, "with": thing}


BOARD = Storyboard("Rain", [
    {"new": [thing("sea", "blue pool", "bottom", words="Sea", size="large"), thing("sun", "sun", "top left")], "chart": None, "say": "The sun warms the sea.",
     "happens": [does("sun", "glows")]},
    {"new": [thing("cloud", "cloud", "top right")], "chart": None, "say": "Water rises and becomes a cloud.", "happens": [does("sea", "flows", "cloud", "droplet"), does("sun", "leaves")]},
    {"new": [thing("gauge", "a glass tube with marks for rain", "right of sea")], "chart": None, "say": "It falls back as rain.", "happens": [does("cloud", "flows", "sea")]},
])
DRAWING = '''```python
def drawing():
    tube = Rectangle(width=2, height=6, color=SKY, fill_opacity=1)
    marks = VGroup(*[Line([-1, y, 0], [0, y, 0], color=NAVY) for y in (-2, 0, 2)])
    return VGroup(tube, marks)
```'''


class Model:
    def __init__(self, *answers):
        self.answers, self.asked = list(answers), []

    def chat(self, messages, **_):
        self.asked.append(messages)
        return type("R", (), {"text": self.answers.pop(0), "seconds": 1.0, "tokens": 9})()


@pytest.fixture
def check(tmp_path):
    return lambda code, stills=False: run_worker({"action": "check", "stills": stills, "code": code, "shape": "16:9"}, tmp_path, 60)


def test_a_storyboard_becomes_a_tidy_scene(check):
    scene = director.Scene(BOARD)
    assert director.wishes(BOARD, is_known) == ["a glass tube with marks for rain"]
    scene.drawings["a glass tube with marks for rain"] = director.draw(Model(DRAWING), "a glass tube with marks for rain", "drawing1", "Why does it rain?", check)
    code = scene.code()
    assert "def drawing1():" in code and "s.add('gauge', drawing1(), at='right of sea'" in code and code.index("s.leave('sun')") < code.index("s.add('cloud'")
    result = check(code, True)
    assert result["ok"], result["error"]
    assert result["issues"] == [] and [text for _, text in result["stills"]] == BOARD.lines()


def test_every_action_and_chart_works(check):
    steps = [
        {"new": [thing("a", "person", "left"), thing("b", "house", "right"), thing("c", "red circle", "bottom", count=4)], "chart": None, "say": "Here are three things.",
         "happens": [does("a", "points", "b"), does("c", "connects"), does("a", "moves", "left of b")]},
        {"new": [], "chart": None, "say": "They change.", "happens": [does("b", "turns", "tree"), does("a", "grows"), does("b", "shrinks")]},
        {"new": [], "chart": {"kind": "bars", "labels": ["Mon", "Tue"], "values": [3, 5]}, "say": "Tuesday has the most.", "happens": [does("a", "shakes")]},
        {"new": [], "chart": {"kind": "line", "points": [[1, 2], [3, 6]], "x": "x", "y": "y"}, "say": "The line goes up 4 and across 2.", "happens": []},
        {"new": [], "chart": {"kind": "formula", "latex": r"\frac{4}{2} = 2"}, "say": "So the slope is 2.", "happens": []},
        {"new": [thing("d", "sun")], "chart": {"kind": "pie", "labels": ["A", "B"], "values": [1, 3]}, "say": "B is larger.", "happens": [does("d", "glows")]},
    ]
    result = check(director.Scene(Storyboard("Everything", steps)).code(), True)
    assert result["ok"], result["error"]
    assert [i for i in result["issues"] if i["kind"] not in ("tiny", "words")] == [] and len(result["stills"]) == 6


def test_a_broken_drawing_becomes_a_card(check):
    for broken in ("def drawing():\n    return VGroup(Circle(radius=nothing))", "I can't."):
        assert director.draw(Model(broken), "a glass tube", "drawing1", "Rain?", check) is None
    result = check(director.Scene(BOARD, cards={"a glass tube with marks for rain"}).code())
    assert result["ok"], result["error"]


@pytest.mark.parametrize("reply, wanted", [
    ("```python\nfrom manim import *\ndef house():\n    return VGroup(Square())\n```", "def d():\n    return VGroup(Square())"),
    ("a = Square()\nb = VGroup(a)", "def d():\n    a = Square()\n    b = VGroup(a)\n    return VGroup(b)"),
])
def test_messy_answers_become_a_drawing(reply, wanted):
    assert director.read_drawing(reply, "d") == wanted


def test_the_checker_sends_back_one_step(monkeypatch, tmp_path):
    board = Storyboard("Rain", copy.deepcopy(BOARD.steps[:2]) + [{**BOARD.steps[2], "new": []}])
    better = {**board.steps[2], "new": [thing("umbrella", "umbrella", "left")]}
    helper = Model(json.dumps(better))
    good = {"pictures": [{"see": "a sea", "true": True, "fits": True}] * 3, "answers": True, "problem": "", "good": True}
    bad = {**good, "good": False, "pictures": [*good["pictures"][:2], {"see": "only a cloud", "true": True, "fits": False}], "problem": "There is no rain."}
    seen = [bad, good]
    monkeypatch.setattr(team.Team, "director", lambda self: helper)
    monkeypatch.setattr(team.Team, "plan", lambda self, *a, **k: board)
    monkeypatch.setattr(reviewer, "review", lambda *a, **k: seen.pop(0))
    steps = []
    result = team.make_video(team.Team(room=None, writer="fake"), "Why does it rain?", tmp_path / "out", render=False, on_step=steps.append)
    assert "umbrella" in result.attempts[0].code
    assert "only a cloud" in helper.asked[0][-1]["content"] and "There is no rain." in helper.asked[0][-1]["content"]
    assert steps == ["Planning the video", "Setting the stage", "Looking at the pictures", "Improving step 3", "Setting the stage", "Looking at the pictures"]
    assert json.loads((tmp_path / "out/team.json").read_text("utf-8"))["verdicts"][1]["answers"]


def test_who_acts_without_coming_on_stage_is_added(check):
    steps = [{"new": [], "chart": None, "say": "Water is cold.", "happens": [does("water", "glows")]},
             {"new": [], "chart": None, "say": "It freezes to ice.", "happens": [does("water", "turns", "ice"), does("ice", "grows")]},
             {"new": [], "chart": None, "say": "The sun shines on it.", "happens": [does("sun", "flows", "above ice", "yellow dots"), does("ice", "moves", "top")]}]
    board = director.cast(Storyboard("Ice", steps))
    assert [[n["name"] for n in s["new"]] for s in board.steps] == [["water"], [], ["sun"]]
    result = check(director.Scene(board).code())
    assert result["ok"] and result["issues"] == [], result


def test_the_stage_is_never_left_empty():
    steps = [{"new": [thing("a", "person")], "chart": None, "say": "One.", "happens": []}, {"new": [], "chart": None, "say": "Two.", "happens": [does("a", "leaves")]},
             {"new": [thing("b", "house")], "chart": None, "say": "Three.", "happens": [does("a", "leaves")]}]
    assert [len(s["happens"]) for s in director.cast(Storyboard("x", steps)).steps] == [0, 0, 1]


def test_points_with_coordinates_become_a_chart():
    a, b = {**thing("a", "red dot"), "words": "(1, 2)"}, {**thing("b", "blue dot"), "words": "(3, 6)"}
    steps = [{"new": [a, b], "chart": None, "say": "Two points.", "happens": [does("a", "glows")]}, {"new": [], "chart": None, "say": "Up by 4.", "happens": [does("b", "moves", "right of a")]}]
    done = director.cast(Storyboard("x", steps)).steps
    assert done[0]["chart"]["points"] == [[1, 2], [3, 6]] and not any(s["new"] or s["happens"] for s in done)


@pytest.mark.parametrize("say, formula", [
    ("We add them together: 4 plus 8 plus 9.", "4 + 8 + 9 = 21"), ("We divide 21 by 3 to find the average.", "21 \\div 3 = 7"), ("The height goes up by 4 (6 minus 2).", "6 - 2 = 4"),
    ("2 divided by 3 is one apple.", "2 \\div 3 \\approx 0.667"), ("So 5 × 4 people shake hands.", "5 \\times 4 = 20"), ("Four divided by two is two.", "4 \\div 2 = 2"), ("One of two people is right.", None), ("It costs 0.5 + 0.25 euros.", "0.5 + 0.25 = 0.75"),
    ("It happened in 1914-1918.", None), ("Half is 1/2 of it.", None), ("Divide 3 by 0.", None), ("2 plus 3 times 4.", None), ("It is 5 times 4, divided by 2.", "5 \\times 4 \\div 2 = 10"), ("There are 5 people.", None), ("First 1 + 1, then 2 + 2.", None)])
def test_calculations_in_captions(say, formula):
    assert (director.calculation(say) or (None,))[0] == formula


def test_a_calculation_is_written_on_the_stage():
    steps = [{"new": [thing("box", "box"), thing("box", "box")], "chart": None, "say": "Two boxes, 4 + 8.", "happens": []}, {"new": [], "chart": None, "say": "Add 4 plus 8.", "happens": [does("box", "glows")]},
             {"new": [thing("sum", "number 12")], "chart": None, "say": "The sum is 12.", "happens": []}, {"new": [thing("half", "scissors")], "chart": None, "say": "Now divide 12 by 2.", "happens": []}]
    first, second, same, third = director.cast(Storyboard("x", steps)).steps
    assert not first["chart"] and second["chart"]["latex"] == "4 + 8 = 12" and not second["happens"] and not same["new"] and not same["chart"] and third["new"] and not third["chart"]


def test_balls_that_stand_for_numbers():
    balls = [thing(f"number {n}", "red circle", words=str(n), size=size) for n, size in ((4, "small"), (8, "medium"), (9, "large"))]
    steps = [{"new": balls, "chart": None, "say": "Three numbers.", "happens": []}, {"new": [], "chart": None, "say": "Add 4 plus 8 plus 9.", "happens": [does("number 4", "flows", "number 8", "dots")]}]
    first, second = director.cast(Storyboard("x", steps)).steps
    assert {n["size"] for n in first["new"]} == {"medium"} and second["chart"]["latex"] == "4 + 8 + 9 = 21"


def test_the_name_says_what_to_draw():
    things = [thing("plant", "green strip"), thing("sun", "yellow circle"), thing("number 4", "red circle"), thing("me", "me"), thing("apple", "an apple cut in half with its seeds"), thing("bank", "bank"), thing("honey", "golden liquid"), thing("rain", "droplet")]
    drawn = director.cast(Storyboard("x", [{"new": things, "chart": None, "say": "All of them.", "happens": []}]), {"me": "head"}).steps[0]["new"]
    assert [n["draw"] for n in drawn] == ["green plant", "sun", "red circle", "me", "an apple cut in half with its seeds", "bank", "yellow honey", "droplet"]


def test_turning_into_something_that_is_there_and_leaving_too_early():
    steps = [{"new": [thing("bottle", "bottle")], "chart": None, "say": "One.", "happens": [does("bottle", "leaves")]},
             {"new": [thing("chips", "grey pellets")], "chart": None, "say": "Two.", "happens": [does("bottle", "turns", "chips")]}]
    first, second = director.cast(Storyboard("x", steps)).steps
    assert not first["happens"] and len(second["new"]) == 1 and second["happens"][0]["does"] == "leaves"


@pytest.mark.parametrize("facts, says, right", [
    (["There are 5 people.", "The total is 5 times 4, divided by 2."], ["Dividing ten by two gives five."], "5 \\times 4 \\div 2 = 10"), (["The total is 5 times 4, divided by 2."], ["So there are ten handshakes."], None),
    (["The total is 5 times 4, divided by 2."], ["Divide 20 by 2 to get the answer."], None), (["The Sun is far away."], ["Look."], None), (["2 divided by 3 is about 0.67."], ["Look."], None), (["4 - 9 is below zero."], ["It is 5 below zero."], None)])
def test_a_wrong_result_is_noticed(facts, says, right):
    assert director.forgotten_result(Storyboard("x", [{"new": [], "chart": None, "say": s, "happens": []} for s in says], facts)) == right


def test_a_plan_with_a_wrong_result_is_made_again(monkeypatch):
    def answer(result):
        return json.dumps({"facts": ["The total is 5 times 4, divided by 2."], "title": "Handshakes", "steps": [{"new": [thing("people", "person")], "say": f"There are {result} handshakes."}] * 3})

    helper = Model(answer(5), answer(10))
    monkeypatch.setattr(team.Team, "director", lambda self: helper)
    board = team.Team(room=None, writer="fake").plan("How many handshakes?", "16:9", 20, 0, None)
    assert board.lines()[-1] == "There are 10 handshakes." and "5 × 4 ÷ 2 = 10" in str(helper.asked[1]) and "×" not in str(helper.asked[0][-1])


def test_equal_parts_are_shown(check):
    steps = [{"new": [thing("circle", "circle", words="80")], "chart": None, "say": "This circle is 80.", "happens": []},
             {"new": [thing("quarter", "red apple", words="25%")], "chart": None, "say": "We cut the circle into four equal parts.", "happens": []},
             {"new": [], "chart": None, "say": "One part is 80 divided by 4.", "happens": []}]
    code = director.Scene(director.cast(Storyboard("A quarter", steps))).code()
    assert "s.board(equal_parts(4, label='20'))" in code and "formula('80 \\\\div 4 = 20')" in code and "apple" not in code
    result = check(code)
    assert result["ok"] and result["issues"] == [], result
    road = [{**steps[0], "new": [thing("road", "road"), thing("car", "car")]}, {**steps[1], "new": [], "say": "The trip has 3 equal parts."}]
    assert not director.cast(Storyboard("x", road)).steps[1]["chart"]


def test_the_same_thing_again_moves_there():
    steps = [{"new": [thing("bee", "bee", "left"), thing("hive", "hive", "right")], "chart": None, "say": "A bee.", "happens": []},
             {"new": [thing("bee", "bee", "inside hive")], "chart": None, "say": "It flies home.", "happens": [does("bee", "shakes")]}]
    second = director.cast(Storyboard("x", steps)).steps[1]
    assert not second["new"] and [(h["who"], h["does"], h["to"]) for h in second["happens"]] == [("bee", "moves", "inside hive"), ("bee", "shakes", "")]


def test_turning_around_is_not_turning_into():
    steps = [{"new": [thing("earth", "earth")], "chart": None, "say": "It turns.", "happens": [does("earth", "turns", "right"), does("earth", "turns", "moon")]}]
    assert [(h["does"], h["to"]) for h in director.cast(Storyboard("x", steps)).steps[0]["happens"]] == [("spins", ""), ("turns", "moon")]
    assert "s.spin('earth')" in director.Scene(director.cast(Storyboard("x", steps))).code()


@pytest.mark.parametrize("example", planner.EXAMPLES, ids=lambda e: e["answer"]["title"])
def test_a_good_plan_is_left_alone(example):
    answer = example["answer"]
    board = Storyboard(answer["title"], [planner._complete(s) for s in answer["steps"]], answer["facts"])
    assert director.cast(board).steps == board.steps and director.forgotten_result(board) is None


def test_of_two_towers_the_last_one_is_meant():
    steps = [{"new": [thing("phone", "phone"), thing("tower", "radio tower", words="Tower")], "chart": None, "say": "One.", "happens": [does("phone", "flows", "tower", "signal")]},
             {"new": [thing("tower", "radio tower", words="Other tower")], "chart": None, "say": "Two.", "happens": [does("phone", "flows", "tower", "signal")]},
             {"new": [thing("friend", "person", "right of tower")], "chart": None, "say": "Three.", "happens": [does("tower", "flows", "friend"), does("tower", "leaves"), does("phone", "moves", "left of tower")]}]
    one, two, three = director.cast(Storyboard("x", steps)).steps
    assert one["happens"][0]["to"] == "tower" and two["happens"][0]["to"] == "tower 2" and three["new"][0]["at"] == "right of tower 2" and three["happens"][0]["who"] == "tower 2"
    assert director.motion(two) == "signal travel from phone to tower 2" and director.motion({"happens": [does("a", "glows")]}) == ""


def test_the_viewer_is_told_what_moves(tmp_path):
    (tmp_path / "a.jpg").write_bytes(b"x")
    viewer = Model(json.dumps({"pictures": [{"see": "a", "true": True, "fits": True}], "answers": True, "problem": ""}))
    assert reviewer.review(viewer, "Why?", [(tmp_path / "a.jpg", "It rains.")], motions=["droplets travel from cloud to ground"])["good"]
    assert "Movement in the video: droplets travel from cloud to ground" in str(viewer.asked[0])


def test_something_new_with_the_name_of_what_another_became():
    steps = [{"new": [thing("cold gas", "blue circle")], "chart": None, "say": "One.", "happens": [does("cold gas", "turns", "hot gas")]}, {"new": [thing("hot gas", "red circle")], "chart": None, "say": "Two.", "happens": []}]
    assert len(director.cast(Storyboard("x", steps)).steps[1]["new"]) == 1


def test_a_fraction_is_a_circle_with_parts(check):
    board = director.cast(Storyboard("Fractions", [{"new": [thing("a", "red circle", "left", words="3/4", count=3), thing("b", "blue circle", "right", words="1/8", count=10)], "chart": None, "say": "Three quarters and one eighth.", "happens": []}]))
    code = director.Scene(board).code()
    assert "s.add('a', equal_parts(4, filled=3), at='left', size='large', words='3/4')" in code and "equal_parts(8, filled=1)" in code
    result = check(code)
    assert result["ok"] and result["issues"] == [], result


def test_plain_shapes_get_their_name():
    things = [thing("yeast", "tiny white dot"), thing("dot", "red dot"), thing("number 4", "red circle", words="4"), thing("bank", "bank")]
    code = director.Scene(Storyboard("x", [{"new": things, "chart": None, "say": "All of them.", "happens": []}])).code()
    assert "words='Yeast'" in code and "words='Dot'" not in code and "words='4'" in code and "words='Bank'" not in code


def test_rays_that_fly_are_no_thing_of_their_own():
    steps = [{"new": [thing("sun", "sun"), thing("panel", "solar panel")], "chart": None, "say": "One.", "happens": [does("sun", "flows", "panel", "yellow rays")]},
             {"new": [], "chart": None, "say": "Two.", "happens": [does("yellow rays", "connects"), does("panel", "glows")]}]
    second = director.cast(Storyboard("x", steps)).steps[1]
    assert not second["new"] and [h["does"] for h in second["happens"]] == ["glows"]


def test_an_arrow_does_not_take_the_place_of_a_chart():
    chart = {"kind": "line", "points": [[1, 2], [3, 6]], "x": "", "y": ""}
    steps = [{"new": [], "chart": chart, "say": "A line.", "happens": []}, {"new": [thing("arrow", "blue arrow")], "chart": None, "say": "It rises.", "happens": [does("arrow", "grows")]},
             {"new": [], "chart": None, "say": "By 4.", "happens": [does("arrow", "glows")]}, {"new": [thing("hill", "mountain"), thing("arrow", "arrow")], "chart": None, "say": "Like a hill.", "happens": []}]
    done = director.cast(Storyboard("x", steps)).steps
    assert not done[1]["new"] and not done[1]["happens"] and not done[2]["new"] and not done[2]["happens"] and len(done[3]["new"]) == 2


def test_a_plan_is_changed_as_the_user_wants():
    board = Storyboard("Rain", [{"new": [thing("cloud", "cloud")], "chart": None, "say": "A cloud.", "happens": []}], ["Clouds are water."])
    answer = {"facts": board.facts, "title": "Rain", "steps": [{"new": [{"name": "cloud", "draw": "grey cloud", "at": "top", "size": "huge"}], "say": "A cloud."}]}
    planning = Model(json.dumps(answer), '{"facts": [')
    changed = planner.change(planning, board, "make the cloud grey", "Why does it rain?", "16:9")
    assert changed.steps[0]["new"][0]["draw"] == "grey cloud" and "make the cloud grey" in planning.asked[0][-1]["content"]
    assert planner.change(planning, board, "x", "y", "16:9") is None
    assert director.reworded({"say": "A cloud.", "name": "A cloud."}, {"A cloud.": "One."}) == {"say": "One.", "name": "A cloud."}


def test_the_label_says_which_plate_it_is():
    things = [thing("plate", "grey plate", words="Tectonic plate"), thing("other", "grey plate", words="Another plate"), thing("dinner", "plate", words="Your dinner"), thing("air", "wind", words="Fast air", count=10), thing("wing", "wing"),
              thing("earth", "blue planet"), thing("farmer", "person"), thing("you", "person"), thing("person", "person")]
    drawn = director.cast(Storyboard("x", [{"new": things, "chart": None, "say": "All of them.", "happens": []}])).steps[0]["new"]
    assert [n["draw"] for n in drawn] == ["tectonic plate", "tectonic plate", "plate", "blue dot", "wing", "blue earth", "farmer", "person", "person"]


def test_things_with_the_same_name_act_one_after_the_other():
    steps = [{"new": [thing("box", "box"), thing("box", "box")], "chart": None, "say": "Boxes.", "happens": [does("box", "glows"), does("box", "glows"), does("box", "glows")]}]
    assert [h["who"] for h in director.cast(Storyboard("x", steps)).steps[0]["happens"]] == ["box", "box 2"]


def test_lengths_are_drawn_in_proportion():
    plants = [thing("plant", "green plant", words=f"{n} cm", count=10) for n in (3, 5, 9, 14)]
    steps = [{"new": [p], "chart": None, "say": f"The small plant is {p['words']} tall.", "happens": [does("plant", "grows")]} for p in plants]
    done = director.cast(Storyboard("x", steps)).steps
    assert [n["size"] for s in done for n in s["new"]] == [0.69, 1.14, 2.06, 3.2]
    assert all(n["count"] == 1 for s in done for n in s["new"]) and not any(s["happens"] for s in done)


def test_a_group_stays_a_group():
    steps = [{"new": [thing("friend", "person", count=5), thing("molecule", "red dot", count=8)], "chart": None, "say": "Five people watch the molecules.", "happens": []}]
    assert [n["count"] for n in director.cast(Storyboard("x", steps)).steps[0]["new"]] == [5, 8]


def test_numbers_in_a_chart_are_pointed_out(check):
    chart = {"kind": "line", "points": [[1, 2], [3, 6]], "x": "", "y": ""}
    steps = [{"new": [], "chart": chart, "say": "A line through 2 points.", "happens": []}, {"new": [], "chart": None, "say": "It goes up by 4.", "happens": []}]
    code = director.Scene(Storyboard("Slope", steps)).code()
    assert code.count("point_out") == 1 and "s.point_out('4')" in code
    result = check(code)
    assert result["ok"] and result["issues"] == [], result


def test_things_come_back_after_a_chart():
    house = {**thing("house", "red house"), "at": "left"}
    steps = [{"new": [house], "chart": None, "say": "One.", "happens": []}, {"new": [], "chart": {"kind": "formula", "latex": "x"}, "say": "Two.", "happens": []},
             {"new": [], "chart": None, "say": "Three.", "happens": [does("house", "grows")]}]
    assert director.cast(Storyboard("x", steps)).steps[2]["new"] == [house]


def test_the_photos_of_the_user_are_on_the_stage(tmp_path):
    from PIL import Image

    files = {name: str(tmp_path / f"{name}.png") for name in ("Me", "logo")}
    for name, file in files.items():
        Image.new("RGB", (200, 200 if name == "Me" else 100), "#cc5544").save(file)
    photos = {"me": "head", "logo": "picture"}
    board = Storyboard("Rain", [{**BOARD.steps[0], "new": [*BOARD.steps[0]["new"], thing("hero", "me", "right", size="large")]}, BOARD.steps[1]])
    scene = director.Scene(director.cast(board, photos), photos=photos)
    assert "s.add('hero', stick_figure('me')" in scene.code() and "s.add('logo', picture('logo')" in scene.code()  # the logo was forgotten by the planner
    for shape in ("16:9", "9:16"):
        result = run_worker({"action": "check", "code": scene.code(), "shape": shape, "pictures": files}, tmp_path / "out", 60)
        assert result["ok"] and result["issues"] == [], result


def test_two_things_with_one_name_both_come_on_stage():
    board = director.cast(Storyboard("Ice", [{"new": [thing("dots", "blue dots", "left"), thing("dots", "blue dots", "right")], "chart": None, "say": "Dots.", "happens": []}]))
    assert [n["name"] for n in board.steps[0]["new"]] == ["dots", "dots 2"]


def test_a_plan_nobody_understands_is_made_again(monkeypatch, tmp_path):
    first, second = (Storyboard(title, [{**s, "new": [n for n in s["new"] if n["name"] != "gauge"]} for s in BOARD.steps]) for title in ("First", "Second"))
    plans, asked = [first, second], []
    bad = {"pictures": [{"see": "nothing", "true": True, "fits": False}] * 3, "answers": False, "problem": "There is only text.", "good": False}
    good = {"pictures": [{"see": "rain", "true": True, "fits": True}] * 3, "answers": True, "problem": "", "good": True}
    seen = [bad, good]
    monkeypatch.setattr(team.Team, "director", lambda self: None)
    monkeypatch.setattr(team.Team, "plan", lambda self, *a, extra="", **k: asked.append(extra) or plans.pop(0))
    monkeypatch.setattr(reviewer, "review", lambda *a, **k: seen.pop(0))
    result = team.make_video(team.Team(room=None, writer="fake"), "Why does it rain?", tmp_path / "out", render=False)
    assert "self.title('Second')" in result.attempts[0].code and "There is only text." in asked[1]


def test_a_close_drawing_is_better_than_none(check):
    chosen = planner.choose_drawing(Model('{"drawing": "lotion-bottle", "is_that_thing": true}'), "a plastic bottle", "How is it recycled?")
    assert chosen == "lotion-bottle" and planner.choose_drawing(Model('{"drawing": "nothing fits", "is_that_thing": true}'), "democracy", "?") is None
    assert planner.choose_drawing(Model('{"drawing": "grey-heart", "is_that_thing": false}'), "artery", "How does the heart work?") is None
    board = Storyboard("Bottle", [{"new": [thing("bottle", "a plastic bottle")], "chart": None, "say": "This is a bottle.", "happens": []}] * 1)
    code = director.Scene(board, chosen={"a plastic bottle": "lotion bottle"}).code()
    assert "s.add('bottle', 'lotion bottle', at='middle', size='medium', words='Bottle')" in code and check(code)["ok"]


@pytest.mark.parametrize("recognised", [True, False])
def test_a_new_drawing_only_stays_if_it_is_recognised(monkeypatch, tmp_path, recognised):
    helper = Model('{"drawing": "nothing fits", "is_that_thing": false}', json.dumps({"shows": "a tube"}), json.dumps({"recognised": recognised}))
    monkeypatch.setattr(team.Team, "director", lambda self: helper)
    monkeypatch.setattr(team.Team, "artist", lambda self: Model(DRAWING))
    result = team.make_video(team.Team(room=None, writer="fake"), "Why does it rain?", tmp_path / "out", board=BOARD, review=False, render=False)
    assert "glass tube" not in str(helper.asked[1])  # whoever knows the answer agrees too easily
    assert ("def drawing1():" in result.attempts[0].code) == recognised and ("s.card('Gauge')" in result.attempts[0].code) != recognised


def test_a_cut_off_plan_is_noticed():
    assert planner.plan(Model('{"facts": ["a'), "x") is None


def test_the_examples_for_the_models_are_flawless(check, tmp_path):
    for example in planner.EXAMPLES:
        answer = example["answer"]
        result = check(director.Scene(Storyboard(answer["title"], [planner._complete(s) for s in answer["steps"]])).code())
        assert [planner._short(planner._complete(s)) for s in answer["steps"]] == answer["steps"]
        assert result["ok"] and result["issues"] == [], (answer["title"], result)
    for message in director.START[2::2]:
        assert check(f"from clawkit import *\n\n{director.read_drawing(message['content'], 'd')}\n\nclass Video(ClawScene):\n    def construct(self):\n"
                     "        self.stage.add('it', d(), size='huge')\n        self.stage.show()\n        self.say('A drawing for the test.')\n")["ok"]


def test_who_is_between_two_things_stands_there():
    """A planner wrote the right words and put the new moon on the wrong side."""
    board = Storyboard("t", [
        {"new": [thing("sun", "sun", "top right"), thing("earth", "earth", "center"), thing("moon", "moon", "left of earth")], "chart": None, "say": "The Sun lights up half the Moon.", "happens": [does("sun", "glows")]},
        {"new": [thing("new moon", "grey moon", "left of earth")], "chart": None, "say": "When the Moon is between us and the Sun, we see nothing.", "happens": [does("new moon", "glows")]},
        {"new": [thing("full moon", "white moon", "right of earth")], "chart": None, "say": "When Earth is between the Sun and Moon, we see the whole lit side.", "happens": [does("full moon", "glows")]}])
    steps = director.cast(board).steps
    assert steps[1]["new"][0]["at"] == "between earth and sun"
    assert steps[2]["new"][0]["at"] == "left of earth"


@pytest.mark.parametrize("say", ["The average is between 4 and 9.", "The choice is between a car and a bus.", "There is a gap between the Sun and the Earth."])
def test_other_things_between_change_nothing(say):
    steps = [{"new": [thing("sun", "sun", "left"), thing("earth", "earth", "right"), thing("moon", "moon", "top")], "chart": None, "say": say, "happens": [does("sun", "glows")]}]
    assert director._as_said(steps) == steps


def test_who_moves_to_a_place_does_not_stand_there_before():
    steps = [{"new": [thing("sun", "sun", "top"), thing("earth", "earth", "bottom"), thing("moon", "moon", "between sun and earth")], "chart": None,
              "say": "The Moon moves between the Sun and the Earth.", "happens": [does("moon", "moves", "between sun and earth")]}]
    step = director.cast(Storyboard("t", steps)).steps[0]
    assert step["new"][2]["at"] == "right" and step["happens"][0]["to"] == "between sun and earth"


def _plan(title="A plan"):
    return json.dumps({"facts": ["A fact."], "title": title, "steps": [{"new": [thing("sun", "sun")], "say": "The Sun shines.", "happens": [does("sun", "glows")]}] * 3})


class Room:
    """A room in which only some models can be used."""
    def __init__(self, **models):
        self.models, self.asked = models, []

    def enter(self, model_id, **options):
        self.asked.append((model_id, options.get("careful", False)))
        found = self.models[model_id.replace(".", "_").replace("-", "_")]
        if isinstance(found, Exception):
            raise found
        return found


def test_the_larger_planner_only_plans():
    room = Room(qwen3_5_9b=Model(_plan("Large")), qwen3_5_4b=Model())
    crew = team.Team(room, "qwen3.5-4b", thinker="qwen3.5-9b")
    assert crew.plan("Why does the Sun shine?", "16:9", 20, 0, None).title == "Large"
    crew.director()
    assert room.asked == [("qwen3.5-9b", True), ("qwen3.5-4b", False)] and crew.thinker


class Broken:
    def chat(self, *_, **__):
        raise ConnectionResetError


@pytest.mark.parametrize("large", [team.ModelError("too little memory"), FileNotFoundError("not there"), RuntimeError("does not start"), Broken()])
def test_the_main_model_plans_if_the_larger_one_cannot(large):
    crew = team.Team(Room(qwen3_5_9b=large, qwen3_5_4b=Model(_plan("Small"))), "qwen3.5-4b", thinker="qwen3.5-9b")
    assert crew.plan("Why does the Sun shine?", "16:9", 20, 0, None).title == "Small" and crew.thinker == ""


def test_a_broken_main_model_is_no_secret():
    with pytest.raises(ConnectionResetError):
        team.Team(Room(qwen3_5_4b=Broken()), "qwen3.5-4b").plan("Why does the Sun shine?", "16:9", 20, 0, None)


@pytest.mark.parametrize("name, draw, wanted", [("rain", "water", "rain"), ("water", "water", "water"), ("ice", "blue water", "ice"), ("lake", "water", "water")])
def test_rain_is_no_pool(name, draw, wanted):
    steps = [{"new": [thing(name, draw)], "chart": None, "say": "It is wet.", "happens": []}]
    assert director.cast(Storyboard("t", steps)).steps[0]["new"][0]["draw"] == wanted


def test_an_orbit_goes_around_the_earth(check):
    """It was a line across the Earth first, and then a ring with a diamond."""
    steps = [{"new": [thing("earth", "earth", "center"), thing("orbit", "dotted line", "around earth")], "chart": None, "say": "The Moon has an orbit.", "happens": []}]
    orbit = director.cast(Storyboard("t", steps)).steps[0]["new"][1]
    assert orbit["draw"] == "grey ring circle" and not director.drawing_for(orbit["draw"]) and orbit["size"] > 2.0
    assert check(director.Scene(director.cast(Storyboard("t", steps))).code())["ok"]


@pytest.mark.parametrize("sun, side", [("top left", "right of earth"), ("right", "left of earth"), ("top", "below earth")])
def test_opposite_means_on_the_other_side(sun, side):
    steps = [{"new": [thing("sun", "sun", sun), thing("earth", "earth", "center")], "chart": None, "say": "The Sun shines.", "happens": []},
             {"new": [thing("full moon", "moon", "opposite the sun")], "chart": None, "say": "When it is opposite the Sun, we see all of it.", "happens": []}]
    assert director.cast(Storyboard("t", steps)).steps[1]["new"][0]["at"] == side


def test_a_sphere_is_a_shape():
    assert all(map(is_known, ("dark grey sphere", "white sphere", "glowing orb")))


@pytest.mark.parametrize("place, drawn", [("inside person", "human body"), ("right of person", "person")])
def test_what_is_inside_a_person_is_not_in_the_face(place, drawn):
    steps = [{"new": [thing("person", "person", "center"), thing("cell", "cell", place)], "chart": None, "say": "Your body has cells.", "happens": []}]
    assert director.cast(Storyboard("t", steps)).steps[0]["new"][0]["draw"] == drawn
