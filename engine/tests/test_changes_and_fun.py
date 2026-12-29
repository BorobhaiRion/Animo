"""Changes that the program makes by itself, and the cartoons of the fun mode."""

import json

import pytest
from clawkit_words import drawing_for
from generator import cartoon, changes, director, mechanism
from generator.pipeline import run_worker
from generator.planner import Storyboard


def thing(name, draw=None, at="left", size="medium"):
    return {"name": name, "draw": draw or name, "at": at, "size": size, "words": "", "count": 1}


@pytest.fixture
def free():
    return Storyboard("The egg", [
        {"new": [thing("hen", "chicken"), thing("egg", at="right")], "chart": None, "say": "The hen has an egg.", "happens": []},
        {"new": [], "chart": None, "say": "The egg is warm.", "happens": [{"who": "egg", "does": "glows", "to": "", "with": ""}]},
        {"new": [thing("chick", "chick", "above egg")], "chart": None, "say": "A chick comes out of the egg.", "happens": []}], ["Eggs hatch."])


def script(number=0):
    return json.loads(json.dumps(cartoon.EXAMPLES[number]["answer"]))


def make(board, *edits):
    changer = changes.Changer(board)
    changer.make(list(edits))
    return changer


@pytest.mark.parametrize(("text", "settings"), [
    ("it's too fast", ["slower"]), ("please make the video slower", ["slower"]), ("make it funnier", ["funny"]), ("remove all the labels", ["no labels"]), ("make it vertical and add a voice", ["with voice", "tall"]),
    ("more colorful", ["style cartoon"]), ("white background please", ["style paper"]), ("without sound effects", ["no sounds"])])
def test_clear_wishes_need_no_ai(text, settings):
    assert sorted(changes.clear(text).settings) == sorted(settings)


@pytest.mark.parametrize("text", ["make the car slower than the bus", "the dog should be funnier", "a longer neck for the giraffe", "make the circle red", "but how did the dinosaurs die", "a square on each side"])
def test_wishes_about_one_thing_are_read_by_the_ai(text):
    assert changes.clear(text) is None


def test_a_small_change_leaves_everything_else(free):
    done = make(free, {"do": "draw", "what": "egg", "to": "blue"}, {"do": "bigger", "what": "egg"}, {"do": "say", "step": 2, "to": "The egg is very warm."})
    egg = done.board.steps[0]["new"][1]
    assert egg["draw"] == "blue egg" and egg["size"] == "huge" and done.board.steps[1]["say"] == "The egg is very warm."
    assert done.board.steps[2] == free.steps[2] and done.board.steps[0]["new"][0] == free.steps[0]["new"][0] and free.steps[0]["new"][1]["draw"] == "egg"
    assert len(done.did) == 3 and not done.left


def test_things_can_leave_come_and_act(free):
    done = make(free, {"do": "remove", "what": "hen"}, {"do": "add", "step": 2, "what": "sun", "to": "sun", "at": "above egg"}, {"do": "act", "step": 3, "what": "chick", "does": "moves", "to": "away"})
    assert [n["name"] for n in done.board.steps[0]["new"]] == ["egg"] and done.board.steps[1]["new"][0]["at"] == "above egg"
    assert done.board.steps[2]["happens"][-1] == {"who": "chick", "does": "moves", "to": "right", "with": ""}
    dropped = make(free, {"do": "drop", "step": 1}).board
    assert len(dropped.steps) == 2 and "egg" in [n["name"] for n in dropped.steps[0]["new"]], "the egg is still needed"


def test_a_ready_made_explanation_is_changed_in_its_form():
    example = next(e["answer"] for e in mechanism.EXAMPLES if e["answer"]["part"] == "way")
    board = mechanism.build(example)
    first, last = example["places"][0]["name"], example["places"][-1]["name"]
    done = make(board, {"do": "draw", "what": first.lower(), "to": "red car"}, {"do": "name", "what": last.lower(), "to": "Mia"}, {"do": "say", "step": 2, "to": "A new sentence."})
    given = done.board.steps[0]["chart"]["with"]
    assert given["draws"][0] == "red car" and given["names"][-1] == "Mia" and done.board.steps[1]["say"] == "A new sentence."
    again = make(done.board, {"do": "draw", "what": first.lower(), "to": "bus"}).board
    assert again.steps[1]["say"] == "A new sentence." and again.steps[0]["chart"]["with"]["names"][-1] == "Mia", "earlier changes stay"


def test_a_cartoon_can_be_changed():
    board = cartoon.board(script())
    done = make(board, {"do": "smaller", "what": "tooth"}, {"do": "act", "step": 1, "what": "tooth", "does": "sleeps", "to": ""}, {"do": "draw", "what": "germ", "to": "green microbe"})
    given = done.board.steps[0]["chart"]["with"]
    assert given["cast"][0][2] == "medium" and given["beats"][0]["does"] == "sleeps" and given["cast"][1][1] == "green microbe"


def test_a_missed_thing_has_to_be_in_the_next_video():
    assert changes.asked_for("but i asked Dinosaur died how") == ("dinosaur",)
    assert changes.asked_for("no trees, show the volcano and a sad sun") == ("volcano", "sun")
    assert changes.asked_for("make a better video, this is boring") == ()


def test_pace_and_names_belong_to_the_scene():
    code = "from clawkit import *\n\n\nclass Video(ClawScene):\n    def construct(self):\n        self.title('A')\n"
    slow = changes.with_how(code, {"pace": 1.35, "labels": False})
    assert changes.how_of(slow) == {"pace": 1.35, "labels": False} and changes.with_how(slow, {"pace": 1.0}) == code


def test_every_example_is_a_good_script():
    for e in cartoon.EXAMPLES:
        assert cartoon.weak(e["answer"]) == [], e["question"]
        assert all(drawing_for(b["with"]) for b in e["answer"]["beats"] if b["with"]), e["question"]


def test_mistakes_in_a_script_are_put_right():
    form = script()
    form["beats"][1].update(does="eats", to="Nobody")
    form["beats"][2].update(who="Somebody else", shouts=form["beats"][0]["shouts"])
    form["place"] = "space"
    beats = cartoon.board(form).steps[0]["chart"]["with"]
    assert beats["place"] == "body" or beats["place"] == "nature"
    assert beats["beats"][1]["does"] == "dances" and beats["beats"][2]["who"] == "Tooth" and "shouts" not in beats["beats"][2]


def test_app_and_kit_know_the_same_actions():
    from clawkit import theme
    from clawkit.story import DOES, FEELS
    assert DOES == cartoon.DOES and FEELS == cartoon.FEELS and set(cartoon.PLACES) == set(theme.PLACES) - {""}


@pytest.mark.parametrize("shape", ["16:9", "9:16", "1:1"])
def test_every_action_can_be_played(tmp_path, shape):
    beats = [{"say": f"This is number {i}.", "who": "Cat" if i % 2 else "Sun", "does": does, "to": "Rock" if does not in ("becomes", "talks") else "", "with": "tree" if does == "becomes" else "snowflake" if does == "throws" else "",
              "feels": cartoon.FEELS[i % len(cartoon.FEELS)], "shouts": f"Hello {i}!" if i % 2 else ""} for i, does in enumerate(cartoon.DOES)]
    half = beats[::3] if shape == "16:9" else beats[1::3] if shape == "9:16" else beats[2::3]
    form = {"facts": ["x"], "title": "All of them", "place": "city", "cast": [{"name": "Sun", "draw": "sun", "size": "small"}, {"name": "Cat", "draw": "cat", "size": "big"}, {"name": "Rock", "draw": "rock", "size": "medium"}], "beats": half}
    result = run_worker({"action": "check", "code": director.Scene(director.cast(cartoon.board(form))).code(), "shape": shape, "style": "cartoon"}, tmp_path, 100)
    assert result["ok"], result["error"]
    assert not [i for i in result["issues"] if i["kind"] in ("overlap", "small")], result["issues"]


def test_the_pace_changes_the_length(tmp_path):
    code = "from clawkit import *\nclass Video(ClawScene):\n    def construct(self):\n{}        self.show(Circle())\n        self.say('This is a circle with a round line.')\n        self.play(Rotate(Square()), run_time=3)\n"
    usual, slow = (run_worker({"action": "check", "code": code.format(how), "shape": "16:9"}, tmp_path / str(i), 60) for i, how in enumerate(("", "        self.pace(1.5)\n")))
    assert usual["ok"] and slow["ok"] and 1.25 < slow["duration"] / usual["duration"] < 1.6


def test_a_speech_bubble_can_be_changed():
    board = cartoon.board(script())
    done = make(board, {"do": "shout", "what": "brush", "step": 1, "to": "Out with you!"})
    beats = done.board.steps[0]["chart"]["with"]["beats"]
    assert beats[4]["shouts"] == "Out with you!" and beats[0]["shouts"] == "Look at me sparkle!" and done.did == ['brush says "Out with you!"']
    # small models sometimes take what somebody should say for a name
    assert make(board, {"do": "name", "what": "germ", "to": "Oops, wrong tooth!"}).board.steps[0]["chart"]["with"]["cast"][1][0] == "Germ"


def test_what_crashes_really_goes_there():
    plan = Storyboard("Crash", [{"new": [thing("earth", at="middle"), thing("asteroid", "rock", "top right")], "chart": None, "say": "A huge asteroid crashes into the Earth.", "happens": [{"who": "asteroid", "does": "flows", "to": "earth", "with": "dust"}]}])
    assert {"who": "asteroid", "does": "moves", "to": "earth", "with": ""} in director.cast(plan).steps[0]["happens"]


def test_removing_something_needs_no_ai(free):
    assert changes.understand(None, free, "remove step 3").edits == [{"do": "drop", "step": 3}]
    assert changes.understand(None, free, "Please delete the last sentence.").edits == [{"do": "drop", "step": 3}]
    assert changes.understand(None, free, "remove the hen").edits == [{"do": "remove", "what": "hen"}]


def test_the_scientific_word_is_in_the_title():
    from generator.planner import with_word
    assert with_word("From wet to dry", "evaporation") == "Evaporation: from wet to dry"
    assert with_word("What rust needs", "rust") == "What rust needs" and with_word("A long way home", "") == "A long way home"
    form = {**next(e["answer"] for e in mechanism.EXAMPLES if e["answer"]["part"] == "way"), "scientific_word": "network"}
    board = mechanism.build(form)
    assert board.title.startswith("Network: ") and make(board, {"do": "title", "to": "My title"}).board.title == "My title"


def test_what_a_sentence_is_not_about_steps_back(free, tmp_path):
    free.steps[1]["new"] = [thing("sun", at="top")]
    free.steps[1]["say"] = "The sun keeps the egg warm."
    code = director.Scene(free).code()
    assert "s.focus('egg', 'sun')" in code and code.count("s.focus(") == 2, code
    check = code + "        a = s.actors['hen']\n        assert a.dim and max(m.get_fill_opacity() for m in a.group.family_members_with_points()) < 0.5\n        s.focus()\n        assert not a.dim and abs(max(m.get_fill_opacity() for m in a.group.family_members_with_points()) - 1) < 0.01\n"
    result = run_worker({"action": "check", "code": check, "shape": "16:9"}, tmp_path, 60)
    assert result["ok"], result["error"]


def test_the_ai_hears_who_a_video_is_for(monkeypatch):
    from generator import planner, team
    heard = []
    monkeypatch.setattr(planner, "plan", lambda model, prompt, shape, seconds, seed, extra, cancel, liked: heard.append((prompt, extra)))
    crew = team.Team(None, "m", whom="child")
    monkeypatch.setattr(crew, "planner", lambda: "model")
    crew._think("Show a bus", "16:9", 20, 0, " more", None)
    assert heard == [("Show a bus", " more" + team.LEVELS["child"])]
    assert not any(c.isdigit() for text in team.LEVELS.values() for c in text), "a number would look like a part of the idea"


def test_who_was_eaten_comes_back_in_the_old_size(tmp_path):
    form = {**script(2), "beats": [{"say": "One.", "who": "Moon", "does": "eats", "to": "Rock", "with": "", "feels": "happy", "shouts": ""}, {"say": "Two.", "who": "Rock", "does": "talks", "to": "", "with": "", "feels": "calm", "shouts": ""}]}
    code = director.Scene(director.cast(cartoon.board(form))).code() + "        rock = s._board[-1]\n        assert rock.height > 0.8, rock.height\n"
    result = run_worker({"action": "check", "code": code, "shape": "16:9", "style": "cartoon"}, tmp_path, 60)
    assert result["ok"], result["error"]


def test_grease_is_no_water_and_a_chameleon_is_drawn():
    from clawkit_words import colour_in, drawing_for

    assert [(drawing_for(w), colour_in(w)) for w in ("oil drop", "grease", "water drop", "green droplet")] == [("droplet", "yellow"), ("droplet", "yellow"), ("droplet", None), ("droplet", "green")]
    assert drawing_for("oil") == "oil-drum" and colour_in("oil") is None and drawing_for("chameleon") == "lizard"


def test_pictures_in_diagrams_have_the_colour_that_was_asked_for():
    from clawkit.works import _picture

    looks = [{p.get_fill_color().to_hex() for p in _picture(draw, "", 1).family_members_with_points()} for draw in ("water drop", "oil drop", "red car", "car")]
    assert looks[0] != looks[1] and looks[2] != looks[3]
