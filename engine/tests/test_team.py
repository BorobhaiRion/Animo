"""Planner, artist and checker, with a stand-in for the models. The scenes themselves are really tested."""

import copy
import json

import pytest
from clawkit_words import drawing_for, is_known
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
    monkeypatch.setattr(team.Team, "director", lambda self, start=None: helper)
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
    monkeypatch.setattr(team.Team, "director", lambda self, start=None: helper)
    board = team.Team(room=None, writer="fake").plan("How many handshakes?", "16:9", 20, 0, None, tries=1)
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
    monkeypatch.setattr(team.Team, "director", lambda self, start=None: None)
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
    monkeypatch.setattr(team.Team, "director", lambda self, start=None: helper)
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
    assert crew.plan("Why does the Sun shine?", "16:9", 20, 0, None, tries=1).title == "Large"
    crew.director()
    assert room.asked == [("qwen3.5-9b", True), ("qwen3.5-4b", False)] and crew.thinker


class Broken:
    def chat(self, *_, **__):
        raise ConnectionResetError


@pytest.mark.parametrize("large", [team.ModelError("too little memory"), FileNotFoundError("not there"), RuntimeError("does not start"), Broken()])
def test_the_main_model_plans_if_the_larger_one_cannot(large):
    crew = team.Team(Room(qwen3_5_9b=large, qwen3_5_4b=Model(_plan("Small"))), "qwen3.5-4b", thinker="qwen3.5-9b")
    assert crew.plan("Why does the Sun shine?", "16:9", 20, 0, None, tries=1).title == "Small" and crew.thinker == ""


def test_a_broken_main_model_is_no_secret():
    with pytest.raises(ConnectionResetError):
        team.Team(Room(qwen3_5_4b=Broken()), "qwen3.5-4b").plan("Why does the Sun shine?", "16:9", 20, 0, None, tries=1)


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


def _cast(*steps, facts=()):
    full = [{"new": [{"words": "", "count": 1, "size": "medium", **n} for n in s.get("new", [])], "chart": s.get("chart"), "say": s["say"],
             "happens": [{"to": "", "with": "", **h} for h in s.get("happens", [])]} for s in steps]
    return director.cast(Storyboard("Title", full, list(facts))).steps


def test_a_wire_between_two_things_reaches_both():
    steps = _cast({"new": [{"name": "battery", "draw": "battery", "at": "left"}, {"name": "bulb", "draw": "light bulb", "at": "right"}], "say": "A battery and a bulb."},
                  {"new": [{"name": "wire", "draw": "grey line", "at": "between battery and bulb"}], "say": "A wire connects them.", "happens": [{"who": "battery", "does": "connects", "to": "wire"}]})
    assert not steps[1]["new"] and [(h["who"], h["does"], h["to"]) for h in steps[1]["happens"]] == [("battery", "points", "bulb")]


def test_two_amounts_of_money_become_bars():
    steps = _cast({"new": [{"name": "income", "draw": "up arrow", "at": "left", "words": "100 euros"}, {"name": "spending", "draw": "down arrow", "at": "right", "words": "110 euros"}], "say": "It earns 100 and spends 110."},
                  {"say": "That is 10 more.", "happens": [{"who": "spending", "does": "grows"}]})
    assert steps[0]["chart"] == {"kind": "bars", "labels": ["Income", "Spending"], "values": [100, 110]} and not steps[1]["new"]


def test_twelve_clocks_need_a_reason():
    clock = {"name": "time", "draw": "clock", "at": "right", "words": "2 hours", "count": 12}
    assert _cast({"new": [clock], "say": "You drive for 2 hours."})[0]["new"][0]["count"] == 1
    assert _cast({"new": [clock], "say": "Here are twelve clocks."})[0]["new"][0]["count"] == 12
    assert _cast({"new": [{**clock, "draw": "red dot", "name": "electron", "words": "Electrons"}], "say": "Electrons."})[0]["new"][0]["count"] == 12


def test_you_and_your_body_are_one_person():
    steps = _cast({"new": [{"name": "you", "draw": "person", "at": "middle"}], "say": "You sleep."},
                  {"new": [{"name": "body", "draw": "body", "at": "bottom"}, {"name": "heart", "draw": "heart", "at": "inside body"}], "say": "Your heart slows down.", "happens": [{"who": "body", "does": "glows"}]})
    assert steps[0]["new"][0]["draw"] == "human body" and [n["name"] for n in steps[1]["new"]] == ["heart"]
    assert steps[1]["new"][0]["at"] == "inside you" and steps[1]["happens"][0]["who"] == "you"


def test_a_plane_that_lands_starts_far_away():
    steps = _cast({"new": [{"name": "runway", "draw": "road", "at": "middle"}, {"name": "plane", "draw": "airplane", "at": "above runway"}], "say": "A plane comes."},
                  {"say": "It lands.", "happens": [{"who": "plane", "does": "moves", "to": "runway"}]})
    assert steps[0]["new"][1]["at"] == "top left"


def test_a_step_without_anything_shows_the_flow_again():
    steps = _cast({"new": [{"name": "hand", "draw": "hand", "at": "left"}, {"name": "metal", "draw": "metal block", "at": "right"}], "say": "Touch it.", "happens": [{"who": "hand", "does": "flows", "to": "metal"}]},
                  {"say": "Heat flows into the metal."})
    assert steps[1]["happens"][0]["does"] == "flows"


def test_similar_questions_get_similar_examples():
    assert "insurance" in planner.closest("What is a tax?")[0]["question"] and "stone" in planner.closest("Why is ice lighter than water?")[0]["question"]
    assert len(planner.closest("Qwxyz?")) == 2


def test_every_plan_of_the_library_is_complete_and_has_its_drawings():
    from clawkit_words import is_known
    for entry in planner.LIBRARY:
        board = director.cast(Storyboard("", [planner._complete(s) for s in entry["answer"]["steps"]], entry["answer"]["facts"]))
        assert not director.wishes(board, is_known), entry["question"]
        charts = [any(s["chart"] for s in board.steps[:i + 1]) and not s["new"] for i, s in enumerate(board.steps)]  # a chart stays, and the text explains it
        assert all(s["happens"] or chart for s, chart in zip(board.steps, charts)) and entry["answer"]["picture"], entry["question"]
        assert all(len(s["say"].split()) <= 14 for s in board.steps), entry["question"]


def test_a_wire_ends_at_the_thing_that_comes_later():
    steps = _cast({"new": [{"name": "battery", "draw": "battery", "at": "center"}], "say": "A battery."},
                  {"new": [{"name": "wire", "draw": "wire", "at": "connecting to battery"}], "say": "A wire.", "happens": [{"who": "battery", "does": "flows", "to": "wire"}]},
                  {"new": [{"name": "bulb", "draw": "bulb", "at": "end of wire"}], "say": "A bulb.", "happens": [{"who": "wire", "does": "flows", "to": "bulb"}]})
    assert not steps[1]["new"] and steps[1]["happens"][0]["to"] == "right"
    assert [(h["who"], h["does"], h["to"]) for h in steps[2]["happens"]] == [("battery", "points", "bulb"), ("battery", "flows", "bulb")] and steps[2]["new"][0]["at"] == "right of battery"


def _lines(*steps):
    return director.Scene(Storyboard("Title", _cast(*steps))).code()


def test_what_goes_to_the_same_side_goes_at_the_same_time():
    code = _lines({"new": [{"name": "red", "draw": "red ball", "at": "top left"}, {"name": "blue", "draw": "blue ball", "at": "top right"}], "say": "They fall.",
                   "happens": [{"who": "red", "does": "moves", "to": "bottom"}, {"who": "blue", "does": "moves", "to": "bottom"}, {"who": "red", "does": "glows"}]})
    assert "s.free_fall = True" in code and "s.move(['red', 'blue'], 'bottom')" in code and code.index("s.move(") < code.index("s.glow('red')")


def test_colours_words_and_new_charts():
    code = _lines({"new": [{"name": "metal", "draw": "metal block", "at": "left"}, {"name": "end", "draw": "text", "at": "right", "words": "Gravity is fair", "count": 10}], "say": "Look.", "happens": [{"who": "metal", "does": "turns", "to": "blue"}]},
                  {"chart": {"kind": "timeline", "events": [{"when": "2019", "what": "Idea"}, {"when": "2021", "what": "Shop"}]}, "new": [{"name": "f", "draw": "formula", "at": "left", "words": "x"}], "say": "A timeline."},
                  {"chart": {"kind": "grid", "rows": 3, "columns": 4}, "say": "A grid."})
    assert "s.paint('metal', 'blue')" in code and "s.number('Gravity is fair')" in code and "count" not in code
    assert "timeline([('2019', 'Idea'), ('2021', 'Shop')])" in code and "grid(3, 4)" in code and "s.add('f'" not in code


def test_all_of_that_can_be_drawn(check):
    code = _lines({"new": [{"name": "red", "draw": "red ball", "at": "top left"}, {"name": "blue", "draw": "blue ball", "at": "top right"}, {"name": "metal", "draw": "metal block", "at": "touching red and blue"}], "say": "They fall.",
                   "happens": [{"who": "red", "does": "moves", "to": "bottom"}, {"who": "blue", "does": "moves", "to": "bottom"}, {"who": "metal", "does": "turns", "to": "blue"}]},
                  {"new": [{"name": "end", "draw": "text", "at": "top", "words": "Gravity is fair"}], "say": "It is fair.", "happens": [{"who": "red", "does": "flows", "to": "up"}]},
                  {"chart": {"kind": "timeline", "events": [{"when": "2019", "what": "Idea"}, {"when": "2021", "what": "Shop"}]}, "say": "A timeline."},
                  {"chart": {"kind": "grid", "rows": 3, "columns": 4}, "say": "A grid."})
    result = check(code)
    assert result["ok"], result["error"]
    assert result["issues"] == []


def test_things_really_fall():
    from clawkit.stage import Stage
    from clawkit import ClawScene as Plain

    stage = Stage(Plain())
    stage.scene.play = lambda *a, **k: None
    stage.free_fall = True
    for name, at in (("red", "top left"), ("blue", "top right")):
        stage.add(name, f"{name} ball", at=at)
    stage.show()
    high = stage.actors["red"].spot[1]
    stage.move(["red", "blue"], "bottom")
    assert high - stage.actors["red"].spot[1] > 2 and stage.actors["red"].spot[1] == pytest.approx(stage.actors["blue"].spot[1]) and stage.actors["red"].spot[0] < 0 < stage.actors["blue"].spot[0]


def test_loose_years_become_a_timeline_that_grows():
    steps = _cast({"new": [{"name": "timeline", "draw": "grey line", "at": "middle"}, {"name": "a", "draw": "dot", "at": "left", "words": "2019 Idea"}], "say": "It began in 2019."},
                  {"new": [{"name": "b", "draw": "dot", "at": "right", "words": "2021"}], "say": "The first shop opened in 2021.", "happens": [{"who": "b", "does": "moves", "to": "timeline"}]},
                  {"new": [{"name": "name", "draw": "text", "at": "middle", "words": "Lumo Coffee"}], "say": "It is called Lumo Coffee."})
    assert steps[1]["chart"]["events"] == [{"when": "2019", "what": "Idea"}, {"when": "2021", "what": "The first shop opened"}] and not steps[1]["new"]
    assert steps[2]["new"][0]["words"] == "Lumo Coffee" and not steps[2]["chart"]


def test_labels_are_for_people():
    steps = _cast({"new": [{"name": "red_light", "draw": "red circle", "at": "left", "words": "Red_light"}, {"name": "f", "draw": "text", "at": "right", "words": r"Speed = Distance \div Time"}], "say": "Look."},
                  {"new": [{"name": "sum", "draw": "text", "at": "right", "words": r"150 \div 2 = 75"}], "say": "Now divide."})
    assert [n["words"] for n in steps[0]["new"]] == ["Red light", "Speed = Distance ÷ Time"] and steps[0]["new"][0]["name"] == "red light"
    assert steps[1]["chart"] == {"kind": "formula", "latex": "150 \\div  2 = 75"} and not steps[1]["new"]


def test_two_things_with_one_name_are_both_there():
    steps = _cast({"new": [{"name": "people", "draw": "person", "at": "left", "words": "Person 1"}, {"name": "people", "draw": "person", "at": "right", "words": "Person 2"}, {"name": "box", "draw": "box", "at": "middle"}], "say": "They push.",
                   "happens": [{"who": "people", "does": "flows", "to": "box"}, {"who": "box", "does": "turns", "to": "down"}]})
    assert [n["name"] for n in steps[0]["new"]] == ["person 1", "person 2", "box"] and {n["draw"] for n in steps[0]["new"][:2]} == {"person"}
    assert [(h["who"], h["does"]) for h in steps[0]["happens"]] == [("person 1", "flows"), ("person 2", "flows")]


@pytest.mark.parametrize("wish, name", [("lever down", "seesaw"), ("brain shape", "brain"), ("door open", "door"), ("body outline", "person-standing"), ("red ball", None), ("red arrow", None)])
def test_small_words_do_not_choose_the_drawing(wish, name):
    from clawkit_words import drawing_for
    assert drawing_for(wish) == name


def test_groups_become_rows_of_squares():
    heap = {"name": "dots", "draw": "red circle", "at": "middle", "count": 8}
    steps = _cast({"new": [{"name": "seven", "draw": "text", "words": "7", "at": "left"}], "say": "We need 7 times 8."},
                  {"new": [heap], "say": "We create seven separate groups, each containing eight dots."}, {"say": "Together that is 56."})
    assert [s["chart"] for s in steps[1:]] == [{"kind": "grid", "rows": 7, "columns": 8}, None] and not steps[1]["new"] and not steps[2]["new"]
    code = director.Scene(Storyboard("x", steps)).code()  # drawn once, and it stays
    assert code.count("grid(7, 8)") == 1 and "s.add" not in code.split("grid(7, 8)")[1]
    area = _cast({"new": [heap], "say": "A rectangle is 6 units long and 4 units wide."}, {"new": [heap], "say": "It has 4 rows of 6 squares."}, {"say": "The area is 24."})
    assert area[0]["chart"] == {"kind": "grid", "rows": 4, "columns": 6}


@pytest.mark.parametrize("say", ["There are 3 groups of 5 people waiting.", "We compare 2 groups of 30 patients."])
def test_other_groups_stay_what_they_are(say):
    assert not _cast({"new": [{"name": "people", "draw": "people", "at": "left"}], "say": say}, {"say": "They all go home."})[0]["chart"]


def test_the_earth_goes_around_the_sun_and_not_inside():
    steps = _cast({"new": [{"name": "sun", "draw": "sun", "at": "middle"}, {"name": "earth", "draw": "earth", "at": "around sun"}], "say": "The Earth circles the Sun."})
    assert steps[0]["new"][1]["at"] == "right of sun"


def test_there_is_a_microwave():
    from clawkit_words import drawing_for
    assert drawing_for("microwave") == drawing_for("microwave oven") == "microwave" and drawing_for("wave") != "microwave"


def test_a_text_without_words_is_left_out_and_waves_are_no_oven():
    steps = _cast({"new": [{"name": "oven", "draw": "microwave", "at": "left"}, {"name": "sign", "draw": "text", "at": "right"}], "say": "An oven.", "happens": [{"who": "sign", "does": "connects", "to": "oven"}]},
                  {"new": [{"name": "microwaves", "draw": "wavy blue line", "at": "inside oven"}], "say": "Waves fly.", "happens": [{"who": "microwaves", "does": "glows"}]})
    assert [n["name"] for n in steps[0]["new"]] == ["oven"] and not steps[0]["happens"]
    assert steps[1]["new"][0]["name"] == "waves" and steps[1]["new"][0]["draw"] == "wavy blue line" and steps[1]["happens"][0]["who"] == "waves"


@pytest.mark.parametrize("thinker, ways", [("", []), ("gemma-4-e4b", ["modules"])])
def test_only_a_team_builds_in_modules(monkeypatch, thinker, ways):
    from generator.reader import Brief

    used, asked = [], []
    monkeypatch.setattr(team.Team, "_in_modules", lambda self, *a: used.append("modules"))
    monkeypatch.setattr(team.Team, "_think", lambda self, prompt, shape, seconds, seed, extra, cancel: asked.append(extra) or BOARD)
    team.Team(None, "x", thinker=thinker).plan("bees", "16:9", 20, 0, None, brief=Brief("Show 4 bees", must_show=["4 bees"], avoid=["people"], for_whom="children"), tries=1)
    assert used == ways and asked == [""]  # one model alone keeps more details with only the user's own words


def test_balls_that_only_glow_in_the_air_really_fall(check):
    steps = _cast({"new": [{"name": "red ball", "draw": "red circle", "at": "top left"}, {"name": "blue ball", "draw": "blue circle", "at": "top right"}, {"name": "ground", "draw": "ground", "at": "middle"}], "say": "Two balls."},
                  {"say": "They fall and hit the ground.", "happens": [{"who": "red ball", "does": "glows"}, {"who": "blue ball", "does": "glows"}]})
    assert steps[0]["new"][2]["at"] == "bottom" and [(h["does"], h["to"]) for h in steps[1]["happens"]] == [("moves", "on ground")] * 2


def test_things_in_a_flat_line_are_drawn(check):
    found = check("from clawkit import *\n\nclass Video(ClawScene):\n    def construct(self):\n        s = self.stage\n        s.add('air', 'grey line', at='middle')\n"
                  "        s.add('blue', 'blue dot', at='inside air', size='tiny', words='Blue light')\n        s.show()\n        self.say('Blue.')\n")
    assert found["ok"], found


@pytest.mark.parametrize("draw, words, count", [("small dot", "0.2422 days", 1), ("red circle", "leap year", 1), ("red dot", "Matter", 10)])
def test_a_crowd_needs_a_reason(draw, words, count):
    assert _cast({"new": [{"name": "extra", "draw": draw, "at": "middle", "words": words, "count": 10}], "say": "Something is missing."})[0]["new"][0]["count"] == count


def test_a_text_that_acts_shows_its_words():
    steps = _cast({"new": [{"name": "ball", "draw": "red ball", "at": "left"}], "say": "A ball."}, {"say": "It is fair.", "happens": [{"who": "text", "does": "points", "to": "center", "with": "Gravity is fair"}]},
                  {"say": "The end.", "happens": [{"who": "text", "does": "glows"}, {"who": "ball", "does": "glows"}]})
    assert [(n["name"], n["words"]) for n in steps[1]["new"]] == [("text", "Gravity is fair")] and not steps[1]["happens"]


def test_a_bee_flies_itself():
    steps = _cast({"new": [{"name": "hive", "draw": "hive", "at": "left"}, {"name": "bee", "draw": "bee", "at": "right"}], "say": "A bee.", "happens": [{"who": "bee", "does": "flows", "to": "hive", "with": "bee"}]})
    assert [h["does"] for h in steps[0]["happens"]] == ["moves"]


def _bar(name, count=1, words=""):
    return {"name": name, "draw": "bar", "at": "middle", "count": count, "words": words}


@pytest.mark.parametrize("things, say", [
    ([_bar("monday", 2, "Monday"), _bar("tuesday", 5, "Tuesday")], "Two bars."),
    ([_bar("mon", words="Monday 2 hours"), _bar("tue", words="Tuesday 5 hours")], "Two bars."),
    ([_bar("bar_mon"), _bar("bar_tue")], "Monday has 2 hours, Tuesday has 5 hours."),
])
def test_things_called_bar_are_a_chart_and_one_bar_stands_out(check, things, say):
    steps = _cast({"new": [{"name": "chart", "draw": "chart", "at": "middle"}], "say": "Here comes a chart."}, {"new": things, "say": say},
                  {"new": [{"name": "highlight", "draw": "red glow", "at": "on tuesday"}], "say": "Tuesday has the most hours."})
    assert len(steps) == 2 and steps[0]["chart"] == {"kind": "bars", "labels": ["Monday", "Tuesday"], "values": [2, 5]}
    assert steps[1]["new"] == [] and steps[1]["happens"] == [{"who": "Tuesday", "does": "lights", "to": "", "with": ""}]
    again = director.cast(Storyboard("T", steps))  # a saved plan is staged again when it is changed
    assert again.steps[1]["happens"] == steps[1]["happens"]
    assert check(director.Scene(again).code())["ok"]


def test_balloons_rise_but_the_water_under_the_vapour_stays():
    balloon = {"name": "balloon", "draw": "red circle", "at": "middle", "count": 3}
    up = {"does": "flows", "to": "top", "with": "red dots"}
    steps = _cast({"new": [balloon], "say": "Three balloons."}, {"say": "The balloons float up into the sky.", "happens": [{"who": "balloon", **up}]}, {"say": "Goodbye balloons.", "happens": [{"who": "balloon", **up}]})
    assert steps[0]["new"][0]["draw"] == "balloon" and [(h["does"], h["to"]) for h in steps[1]["happens"]] == [("moves", "top")] and steps[2]["happens"] == []
    steps = _cast({"new": [{"name": "water", "draw": "water", "at": "bottom"}], "say": "Water."}, {"say": "The water vapor rises.", "happens": [{"who": "water", **up}]})
    assert steps[1]["happens"][0]["does"] == "flows"


def test_two_cars_that_drive_towards_each_other_meet_once():
    drive = lambda who, to: {"who": who, "does": "moves", "to": to}  # noqa: E731
    steps = _cast({"new": [{"name": "road", "draw": "road", "at": "bottom"}, {"name": "car", "draw": "green car", "at": "left of road"}], "say": "A car.", "happens": [drive("car", "right")]},
                  {"new": [{"name": "truck", "draw": "truck", "at": "right"}], "say": "A truck.", "happens": [drive("truck", "left")]},
                  {"say": "They drive towards each other and stop in the middle.", "happens": [drive("car", "right"), drive("truck", "right")]})
    assert [[(h["who"], h["does"], h["to"]) for h in s["happens"]] for s in steps] == [[("car", "glows", "")], [("truck", "glows", "")], [("car", "moves", "middle"), ("truck", "moves", "middle")]]
    assert steps[0]["new"][1]["at"] == "left"
    # they drive when the text says so, and not one sentence later
    steps = _cast({"new": [{"name": "bus", "draw": "bus", "at": "left"}, {"name": "taxi", "draw": "taxi", "at": "right"}], "say": "A bus and a taxi."}, {"say": "They drive towards each other until they meet.", "happens": [drive("bus", "middle")]},
                  {"say": "They meet in the middle.", "happens": [drive("taxi", "middle")]})
    assert [len([h for h in s["happens"] if h["does"] == "moves"]) for s in steps] == [0, 2, 0]


def test_a_sad_boy_does_not_smile_and_the_sky_is_no_thing():
    steps = _cast({"new": [{"name": "sky", "draw": "sky", "at": "background"}, {"name": "boy", "draw": "boy", "at": "left", "words": "Sad boy"}, {"name": "girl", "draw": "girl", "at": "right"}], "say": "A sad boy."})
    assert [(n["name"], n["draw"]) for n in steps[0]["new"]] == [("boy", "crying face"), ("girl", "girl")]


def test_years_beside_a_line_become_a_timeline():
    dot = lambda year, at: {"name": year, "draw": "blue dot", "at": at, "words": year}  # noqa: E731
    line = {"name": "line", "draw": "grey line", "at": "middle"}
    made = director.cast(Storyboard("School timeline", [
        {"chart": None, "happens": [], "new": [{"count": 1, "size": "medium", "words": "", **n} for n in new], "say": say} for new, say in (
            ([line], "A timeline of our school."), ([dot("1990", "left")], "The school opened in 1990."), ([dot("2005", "middle"), {"name": "books", "draw": "book", "at": "above 2005", "words": "New library"}], "In 2005, more happened."))]))
    assert [s["chart"]["events"] for s in made.steps] == [[{"when": "1990", "what": "The school opened"}], [{"when": "1990", "what": "The school opened"}, {"when": "2005", "what": "New library"}]]


def test_a_road_reaches_below_both_cars_and_a_card_hides_nothing(check):
    code = ("from clawkit import *\n\nclass Video(ClawScene):\n    def construct(self):\n        s = self.stage\n        s.add('road', 'road', at='bottom')\n        s.add('car', 'car', at='left')\n        s.add('truck', 'truck', at='right')\n"
            "        s.show()\n        a = {n: (x.group.get_left()[0], x.group.get_right()[0]) for n, x in s.actors.items()}\n        assert a['road'][0] <= a['car'][0] + 0.1 and a['road'][1] >= a['truck'][1] - 0.1, a\n"
            "        s.add('box', s.card('A long name'), at='top')\n        s.add('gas', 'blue dot', at='inside box')\n        s.show()\n        assert s.actors['gas'].group.get_top()[1] <= s.actors['box'].group.get_bottom()[1]\n        self.say('Cars.')\n")
    found = check(code)
    assert found["ok"], found


def test_empty_space_is_no_rocket_and_the_new_drawings_are_found():
    assert drawing_for("empty space") is None and drawing_for("space") == "rocket"
    assert [drawing_for(w) for w in ("puddle", "firefly", "thermos flask", "price tag")] == ["puddle", "firefly", "thermos", "label"]


def test_organs_and_technical_things_have_drawings():
    words = "kidney liver intestine neuron antibody transformer resistor circuit piston chromosome mitochondria cell radar beehive fossil eclipse microchip".split()
    assert [w for w in words if not drawing_for(w)] == []
    assert drawing_for("bacteria") == "microbe" and drawing_for("brain cell") == "nerve"


def test_the_drawings_of_others_have_no_lines(check):
    """The app fills shapes and draws no lines, so half of a drawing made of lines would be missing."""
    from pathlib import Path

    import clawkit_words
    for name in ("clawkit_icons.json", "clawkit_drawings.json"):
        icons = json.loads(Path(clawkit_words.__file__).with_name(name).read_text("utf-8"))["icons"]
        assert all("stroke=" not in icon["body"] for icon in icons.values()) and len(icons) > 40
    found = check("from clawkit import *\n\nclass Video(ClawScene):\n    def construct(self):\n        s = self.stage\n        s.add('a', 'kidneys', at='left')\n        s.add('b', 'transformer', at='right')\n        s.show()\n        self.say('Two.')\n")
    assert found["ok"], found


def test_a_dog_looks_where_it_runs_and_stops_in_front_of_the_ball(check):
    found = check("from clawkit import *\n\nclass Video(ClawScene):\n    def construct(self):\n        s = self.stage\n        s.add('dog', 'dog', at='left')\n        s.add('ball', 'red ball', at='right')\n        s.show()\n"
                  "        before = s.actors['dog'].thing.get_points_defining_boundary().copy()\n        s.move('dog', 'next to ball')\n        dog, ball = s.actors['dog'], s.actors['ball']\n"
                  "        assert dog.thing.pose['turn'] > 0.9 and dog.group.get_right()[0] < ball.group.get_left()[0]\n        s.move('dog', 'left')\n        s.move('dog', 'right of ball')\n        assert dog.thing.pose['turn'] > 0.9 and dog.group.get_left()[0] > ball.group.get_right()[0]\n"
                  "        s.move('dog', 'left')\n        assert dog.thing.pose['turn'] < -0.9\n        self.say('A dog runs.')\n")
    assert found["ok"], found


def test_a_car_looks_where_it_drives_and_stops_in_front_of_the_ball(check):
    found = check("from clawkit import *\n\nclass Video(ClawScene):\n    def construct(self):\n        s = self.stage\n        s.add('dog', 'red car', at='left')\n        s.add('ball', 'red ball', at='right')\n        s.show()\n"
                  "        before = s.actors['dog'].thing.get_points_defining_boundary().copy()\n        s.move('dog', 'next to ball')\n        dog, ball = s.actors['dog'], s.actors['ball']\n"
                  "        assert dog.turned and dog.group.get_right()[0] < ball.group.get_left()[0]\n        s.move('dog', 'left')\n        s.move('dog', 'right of ball')\n        assert dog.turned and dog.group.get_left()[0] > ball.group.get_right()[0]\n"
                  "        s.move('dog', 'left')\n        assert not dog.turned\n        self.say('A car drives.')\n")
    assert found["ok"], found


def _step(*things, say="Look.", happens=()):
    return {"new": list(things), "chart": None, "say": say, "happens": list(happens)}


def test_the_program_finds_the_faults_of_a_plan():
    good = Storyboard("Boats", [_step(thing("boat 1", "red boat"), thing("boat 2", "red boat"), thing("sea", "sea"), happens=[does("boat 1", "moves", "right")])])
    assert director.faults("Show 2 red boats", good, is_known) == []
    weak = Storyboard("Boats", [_step(thing("thing", "rusty flux gate"), happens=[does("thing", "glows")])])
    found = " | ".join(director.faults('Show 2 red boats for a 6 year old. End with the words "Good trip".', weak, is_known))
    assert all(part in found for part in ("no drawing for rusty flux gate", "number 2", "nothing is red", '"Good trip"', "only one thing", "nothing moves")) and "number 6" not in found


def test_a_timeline_that_was_asked_for_is_one_and_names_its_events():
    loose = Storyboard("The house", [_step(thing("house", "house"), say="Built in 1972."), _step(thing("panel", "solar panel"), say="Solar panels in 2021.", happens=[does("panel", "moves", "house")])])
    assert "there is no timeline" in director.faults("Timeline of a house: 1972 built, 2021 solar panels.", loose, is_known)
    events = [{"when": "1972", "what": "House built"}, {"when": "1999", "what": "The next event is"}]
    steps = [_step(say="The next event is 1999.") | {"chart": {"kind": "timeline", "events": events}}, _step(say="In 1999, the house got a new roof.")]
    assert "there is no timeline" not in director.faults("Timeline of a house: 1972 built, 1999 new roof.", Storyboard("House", steps), is_known)
    assert [e["what"] for e in director._named_events(steps)[0]["chart"]["events"]] == ["House built", "The house got a new roof"]
    bars = Storyboard("Votes", [_step(thing("picture", "bar chart"), thing("winner", "trophy"), say="Anna 12, Ben 7.", happens=[does("winner", "moves", "picture")])])
    assert "there is no bar chart" in director.faults("Make a bar chart: Anna 12, Ben 7.", bars, is_known)


def test_a_plan_with_faults_is_made_again_and_the_best_one_wins(monkeypatch):
    bad, better, best = (Storyboard(name, [_step(thing("a", "rusty flux gate"), *more, happens=[does("a", "moves", "right")])]) for name, more in (("bad", []), ("better", [thing("b", "sun")]), ("best", [])))
    best = Storyboard("best", [_step(thing("a", "sun"), thing("b", "cloud"), happens=[does("b", "moves", "right")])])
    for made, name, number in (([best], "best", 1), ([bad, best], "best", 2), ([bad, better, bad], "better", 3), ([None, best], "best", 2), ([None, None, None], None, 3)):
        asked, plans = [], list(made)
        monkeypatch.setattr(team.Team, "_think", lambda self, prompt, shape, seconds, seed, extra, cancel: asked.append(extra) or plans.pop(0))
        found = team.Team(None, "x").plan("It rains on a field", "16:9", 20, 0, None)
        assert (found and found.title) == name and len(asked) == number, (name, asked)
    assert "rusty flux gate" not in asked[0]


def test_a_car_that_drives_alone_really_moves_and_its_road_stays(check):
    steps = [_step(thing("road", "road", "bottom"), thing("car", "red car", "left"), say="A car."), _step(say="It drives.", happens=[does("car", "moves", "right")])]
    code = director.Scene(director.cast(Storyboard("Car", steps))).code()
    assert "s.free_way = True" in code
    probe = code.replace("        s.move('car', 'right')", "        a = s.actors\n        before, wide = a['car'].group.get_center()[0], a['road'].group.width\n        s.move('car', 'right')\n"
                         "        assert a['car'].group.get_center()[0] - before > 5 and abs(a['road'].group.width - wide) < 0.1 and abs(a['road'].group.get_center()[0]) < 0.2")
    assert probe != code
    found = check(probe)
    assert found["ok"], found


def test_things_go_to_what_the_sentence_names():
    start = _step(thing("rabbit", "rabbit", "right"), thing("carrot", "carrot", "left"), say="A rabbit waits.")
    for say, goal in (("It hops towards the carrot.", "carrot"), ("It runs past the carrot.", "left"), ("It hops to the left.", "left")):
        assert _cast(start, _step(say=say, happens=[does("rabbit", "moves", "left")]))[1]["happens"][0]["to"] == goal, say


def test_a_finger_that_touches_the_stove_goes_there():
    for say, act in (("Your finger touches the hot stove.", "moves"), ("The finger feels the heat of the stove.", "flows")):
        made = _cast(_step(thing("finger", "hand", "left"), thing("stove", "stove", "right"), say=say, happens=[{**does("finger", "flows", "stove"), "with": "red dots"}]))
        assert made[0]["happens"][0]["does"] == act, say


def test_boats_that_start_together_sail_apart_and_have_their_colours():
    boats = {**thing("boat a", "boat", "left"), "words": "Red boat"}, {**thing("boat b", "boat", "right"), "words": "Blue boat"}
    made = _cast(_step(*boats, say="Two boats start next to each other."), _step(say="They sail away.", happens=[does("boat a", "moves", "right"), does("boat b", "moves", "left")]))
    assert [(n["name"], n["at"], n["draw"]) for n in made[0]["new"]] == [("boat b", "middle", "blue boat"), ("boat a", "right of boat b", "red boat")]


def test_words_mean_what_people_mean():
    assert [drawing_for(w) for w in ("rain cloud", "server", "friend")] == ["cloud-with-rain", "server", "person"]
    assert _cast({"new": [{"name": "friend", "draw": "woman", "at": "left"}], "say": "Your friend."})[0]["new"][0]["draw"] == "woman"
    assert _cast({"new": [{"name": "dirt", "draw": "brown dots", "at": "left", "count": 6}], "say": "The dirt sticks."})[0]["new"][0]["count"] == 6


@pytest.mark.parametrize("winners, kept", [(["Video 1"], 1), (["Video 2", "Video 2"], 1), (["Video 2", "Video 1"], 2)])
def test_the_second_idea_stays_only_if_it_wins_in_both_orders(monkeypatch, tmp_path, winners, kept):
    first, second = (Storyboard(title, [{**s, "new": [n for n in s["new"] if n["name"] != "gauge"]} for s in BOARD.steps]) for title in ("First", "Second"))
    plans, seeds, shown = [first, second], [], []
    judge = Model(*(json.dumps({"video_1": "a", "video_2": "b", "winner": w}) for w in winners))
    monkeypatch.setattr(team.Team, "director", lambda self, start=None: judge)
    monkeypatch.setattr(team.Team, "plan", lambda self, *a, **k: seeds.append(a[3]) or plans.pop(0))
    result = team.make_video(team.Team(room=None, writer="fake"), "Why does it rain?", tmp_path / "out", two=True, review=False, render=False, on_plan=shown.append)
    assert f"self.title('{'First' if kept == 1 else 'Second'}')" in result.attempts[0].code and result.board["title"] == ("First" if kept == 1 else "Second")
    assert judge.answers == [] and len(set(seeds)) == 2 and len(shown) == kept
    assert json.loads((tmp_path / "out/team.json").read_text("utf-8"))["kept"] == kept


@pytest.mark.parametrize("second", [None, OSError("the model stopped")])
def test_without_a_second_idea_the_first_one_stays(monkeypatch, tmp_path, second):
    plans = [Storyboard("First", BOARD.steps[:2]), second]

    def plan(self, *a, **k):
        if isinstance(now := plans.pop(0), Exception):
            raise now
        return now
    monkeypatch.setattr(team.Team, "plan", plan)
    result = team.make_video(team.Team(room=None, writer="fake"), "Why does it rain?", tmp_path / "out", two=True, review=False, render=False)
    assert "self.title('First')" in result.attempts[0].code


def test_a_storyboard_the_user_checked_gets_no_rival(monkeypatch, tmp_path):
    monkeypatch.setattr(team.Team, "plan", lambda *a, **k: pytest.fail("the user has chosen this plan"))
    board = Storyboard("Mine", BOARD.steps[:2])
    assert "self.title('Mine')" in team.make_video(team.Team(room=None, writer="fake"), "Rain?", tmp_path / "out", board=board, two=True, review=False, render=False).attempts[0].code


def test_the_ai_compares_pictures_from_the_whole_film(check, tmp_path):
    film = run_worker({"action": "render", "code": director.Scene(Storyboard("Rain", BOARD.steps[:2])).code(), "shape": "9:16", "quality": "480p"}, tmp_path / "film", 120)
    pictures = reviewer.moments(film["video"])
    assert len(pictures) == 8 and len(set(pictures)) > 4 and all(p.startswith(b"\xff\xd8") for p in pictures)


def test_a_pie_chart_that_was_asked_for_is_none_to_eat():
    wrong = Storyboard("My pocket money", [{"new": [thing("pie", "pie", "center")], "chart": None, "say": "We fill the circle.", "happens": [does("pie", "grows")]}])
    ask = "Make a pie chart of my pocket money: 50 percent savings, 30 percent snacks, 20 percent games."
    board = director.asked_pie(ask, wrong)
    assert board.steps[0]["chart"] == {"kind": "pie", "labels": ["Savings", "Snacks", "Games"], "values": [50, 30, 20]} and "Savings is the largest" in board.steps[1]["say"]
    assert not director.faults(ask, director.cast(board), is_known)
    assert director.asked_pie("Pie chart: work 60%, sleep 40%", wrong).steps[0]["chart"]["labels"] == ["Work", "Sleep"]
    for no in ("How do I bake a pie?", "A pie chart of my week", "Pie chart: 50 percent cats, 20 percent dogs"):  # not asked for, or the numbers are not enough
        assert director.asked_pie(no, wrong) is wrong


def test_a_name_that_is_in_the_chart_is_no_card():
    rain = {"kind": "bars", "labels": ["April", "May", "June"], "values": [60, 45, 20]}
    steps = _cast({"chart": rain, "say": "It rained."}, {"new": [thing("june", "june")], "chart": rain, "say": "June is the driest month.", "happens": [does("June", "glows")]})
    assert steps[0]["chart"] and steps[1] == {**steps[1], "new": [], "chart": None} and [h["does"] for h in steps[1]["happens"]] == ["lights"]


def test_popcorn_is_no_cloud_and_a_clock_shows_its_time(check):
    steps = [{"new": [thing("popcorn", "fluffy white cloud", words="Popcorn"), thing("clock", "clock", "left", words="9:15")], "chart": None, "say": "Popcorn at 9:15.", "happens": []}]
    code = director.Scene(director.cast(Storyboard("x", steps))).code()
    assert "s.add('popcorn', 'popcorn'" in code and "clock('9:15')" in code and check(code)["ok"]


def test_a_timeline_goes_on_in_its_place(check):
    events = [{"when": "2010", "what": "Planted"}, {"when": "2016", "what": "First apples"}, {"when": "2024", "what": "Taller than the house"}]
    steps = [{"new": [], "chart": {"kind": "timeline", "events": events[:n]}, "say": f"Event {n}.", "happens": []} for n in (1, 2, 3)]
    result = check(director.Scene(Storyboard("Tree", steps)).code(), True)
    assert result["ok"] and result["issues"] == [] and len(result["stills"]) == 3, result


def test_a_question_about_pressure_gets_the_moving_part(check):
    from generator import mechanism

    side = lambda n, d, p: {"name": n, "draw": d, "particles": p}  # noqa: E731
    form = {"facts": ["x y z"], "part": "pressure", "title": "Tyre", "left": side("Air inside", "balloon", ["some", "many", "many"]), "right": side("Air outside", "cloud", ["some"] * 3), "wall": "Rubber",
            "steps": [{"open": False, "say": s} for s in ("Both push the same.", "You pump.", "It gets hard.")]}
    model = Model(json.dumps(form))
    board = mechanism.plan(model, "Why does a tyre get hard?")
    assert [bool(s["chart"]) for s in board.steps] == [True, True, False]  # what does not change is not drawn again
    assert check(director.Scene(director.cast(board)).code())["issues"] == []
    assert mechanism.plan(Model(json.dumps({**form, "left": side("Air inside", "balloon", ["some"] * 3)})), "?") is None and mechanism.plan(Model('{"facts": [], "part": "none"}'), "?") is None
    assert mechanism._one_way(["some", "few", "many"]) == ["some", "many", "many"] and mechanism._one_way(["many", "some", "few"]) == ["many", "some", "few"]
    assert mechanism.may_fit("Why does a tyre get hard when I pump it up?") and not mechanism.may_fit("Show a tyre and a pump") and not mechanism.may_fit("How many legs has a spider?")


@pytest.mark.parametrize("shape", ["16:9", "9:16", "1:1"])
def test_a_round_trip_lights_up_where_the_sentence_is(check, tmp_path, shape):
    from generator import mechanism

    form = {"facts": ["x y z"], "part": "loop", "title": "Heating", "intro": "Water goes round the house.", "places": [
        {"name": n, "draw": d, "does": s, "sends": o} for n, d, s, o in (("Boiler", "fire", "The boiler makes it hot.", "hot water"), ("Radiator", "thing without drawing", "The room gets warm.", "cool water"), ("Pump", "gear", "The pump sends it back.", "cool water"))]}
    code = director.Scene(director.cast(mechanism.plan(Model(json.dumps(form)), "How does heating work?"))).code()
    assert "s.light_up('Boiler')" in code and "Radiator: the room gets warm." in code and "s.light_up('Radiator')" in code
    result = run_worker({"action": "check", "code": code, "shape": shape}, tmp_path / "round", 90)
    assert result["ok"] and result["issues"] == [], result


def _filled(answer: dict, question: str = "?"):
    from generator import mechanism

    return mechanism.plan(Model(json.dumps(answer)), question)


def _thought_out() -> list[dict]:
    from generator import mechanism

    return [e for e in [*mechanism.EXAMPLES, *mechanism.LIBRARY] if e["answer"]["part"] != "none"]


@pytest.mark.parametrize("entry", _thought_out(), ids=lambda e: e["question"][:40])
def test_every_thought_out_explanation_is_drawn_well(check, entry):
    board = director.cast(_filled(entry["answer"]))
    scene = director.Scene(board)
    result = check(scene.code())
    assert result["ok"] and result["issues"] == [], (result.get("error"), result["issues"])
    assert not director.faults(entry["question"], board, is_known) and all(len(s["say"].split()) <= 16 for s in board.steps)


@pytest.mark.parametrize("part", ["zoom", "way", "mix", "barrier", "forces", "race"])
@pytest.mark.parametrize("shape", ["9:16", "1:1"])
def test_ways_to_explain_fit_into_every_shape(tmp_path, part, shape):
    entry = next(e for e in _thought_out() if e["answer"]["part"] == part)
    result = run_worker({"action": "check", "code": director.Scene(director.cast(_filled(entry["answer"]))).code(), "shape": shape}, tmp_path, 90)
    assert result["ok"] and result["issues"] == [], result


def test_a_form_that_shows_nothing_is_no_plan():
    forms = {e["answer"]["part"]: e["answer"] for e in _thought_out()}
    still = {**forms["zoom"], "moments": [{"does": "still", "say": "One thing."}, {"does": "still", "say": "The same."}]}
    alike = {**forms["forces"], "pushes": [{**p, "strength": ["some", "some"]} for p in forms["forces"]["pushes"]]}
    turned = _filled({**forms["forces"], "pushes": forms["forces"]["pushes"][::-1]}).steps[0]["chart"]["with"]
    assert turned["one"].startswith("Push of the") and turned["other"] in ("Weight", "Gravity")  # whatever the order, what pushes up is drawn below
    no_wall = {**forms["barrier"], "moments": [{"wall": False, "through": "none", "say": "One thing."}] * 2}
    twice = {**forms["way"], "places": [forms["way"]["places"][0]] * 3}
    assert [_filled(f) for f in (still, alike, no_wall, twice)] == [None] * 4
    strange = {**forms["way"], "places": [{**p, "draw": "quantum foam"} for p in forms["way"]["places"]]}
    assert _filled(strange).steps[0]["chart"]["with"]["draws"] == [""] * len(strange["places"])  # its name is better than a wrong picture


def test_the_points_of_a_text_get_one_picture_each(check):
    from generator import mechanism

    class Talker(Model):
        def use(self, instructions):
            pass
    points = ["We build three raised beds behind the gym in April.", "It costs 380 euros.", "A barrel collects the rain."]
    places = [{"say": "We build three beds behind the gym.", "name": "Beds", "draw": "bed"}, {"say": "It costs 390 euros.", "name": "Money", "draw": "coin"}, {"say": "A barrel collects rain.", "name": "Barrel", "draw": "blorb"}]
    board = mechanism.from_points(Talker(json.dumps({"title": "Our garden with raised beds", "places": places})), "Garden", points)
    given = board.steps[0]["chart"]["with"]
    assert board.steps[1]["say"] == points[1] and given["draws"] == ["seedling", "coin", ""] and board.facts == points  # another number is not taken over
    result = check(director.Scene(director.cast(board)).code())
    assert result["ok"] and result["issues"] == []
