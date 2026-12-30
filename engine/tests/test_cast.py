"""People, animals and birds that move."""

import numpy as np
import pytest
from clawkit import RIGHT, UP, act, character, draw, face, use_style
from clawkit.cast import DOES, FEELS, Character, _BEASTS, _BIRDS, _WHO, _doing, cast_in, doing_in, who
from clawkit.stage import Stage


@pytest.fixture(autouse=True)
def night():
    use_style("night")


def later(somebody, seconds, way=(0, 0, 0)):
    for _ in range(round(seconds * 30)):
        somebody.shift(np.array(way) / 30)
        somebody.live(1 / 30)
    return somebody


def test_everybody_can_be_drawn_and_can_do_everything():
    for name in [*_WHO, *_BEASTS, *_BIRDS]:
        assert np.isfinite(np.vstack([p.points for p in Character(name).parts])).all(), name
    for name in ("man", "dog", "bird"):
        for what in DOES:
            somebody = later(Character(name).do(what, 1.0), 0.5)
            assert np.isfinite(somebody.pose["la0"]) and somebody.height < 6, (name, what)


def test_only_real_characters_live():
    assert who("a brown dog") == ("beast", "dog") and who("old man") == ("person", "grandpa")
    assert who("puppies") is None or who("puppies")[1] == "dog"
    for thing in ("dog food", "hot dog", "teddy bear", "cow milk", "police car", "red blood cell", "human heart", "bird nest", "house", ""):
        assert who(thing) is None, thing
    assert isinstance(Stage._draw("girl"), Character) and not cast_in([Stage._draw("car")])
    assert not cast_in([Stage._draw("girl", False)])  # big crowds are still drawings


def test_legs_walk_when_somebody_is_carried_along_and_stop_afterwards():
    man = character("man", 2.4)
    later(man, 1.0)
    assert man.gait < 0.05
    seen = []
    for _ in range(20):
        later(man, 1 / 30, RIGHT * 1.5)
        seen.append(man.pose["ll0"])
    assert max(seen) - min(seen) > 25 and man.pose["turn"] > 0.6
    later(man, 1.0)
    assert man.gait < 0.05 and abs(man.pose["turn"]) < 0.1
    later(man, 0.6, RIGHT * -1.5)
    assert man.pose["turn"] < -0.6  # it looks where it goes


def test_an_animal_turns_around_and_a_bird_flies():
    dog = later(character("dog"), 0.5, RIGHT * -2)
    assert dog.pose["turn"] < -0.9
    bird = later(character("bird", 1), 0.5, RIGHT * 4)
    assert bird.pose["lift"] == 0.4


def test_it_moves_wherever_it_stands_and_whatever_its_size():
    girl = character("girl", 2.0)
    girl.scale(0.5).shift(RIGHT * 3 + UP).rotate(0.3)
    before = girl.get_center()
    later(girl, 0.5)
    assert np.linalg.norm(girl.get_center() - before) < 0.15 and 0.8 < girl.height < 1.35


def test_moods_and_gestures():
    girl = draw("girl", 2)
    face(girl, "sad")
    assert cast_in([girl])[0].feels == "sad" and cast_in([girl])[0].pose["smile"] < 0
    assert set(FEELS) >= {"happy", "sad", "scared", "angry", "surprised", "proud", "in love", "sleepy", "calm"}
    assert [_doing(w) for w in ("wave", "waving", "Jumps", "celebrate", "sneezes", "nonsense")] == ["waves", "waves", "jumps", "cheers", "shakes", "nods"]
    assert act(girl, "wave").what == "waves"
    assert act(draw("car"), "dance") is not None  # a car hops


def test_a_sentence_is_acted_out():
    assert doing_in("At night, the cat sleeps on the sofa.", "cat") == "sleeps"
    assert doing_in("The girl drinks cold water.", "girl") == "drinks"
    assert doing_in("The boy cries.", "boy") == "cries" and doing_in("The man carries a box.", "old man") == "carries"
    assert doing_in("The dog does not eat it.", "dog") is None and doing_in("The bird has wings.", "bird") is None


def test_a_wish_for_a_colour():
    red = character("red bird")
    assert red.look["fur"] != character("bird").look["fur"]


def test_whoever_is_left_upside_down_gets_up_again_except_after_fainting():
    cat = later(character("cat"), 0.2)
    cat.rotate(np.pi)
    later(cat, 1.5)
    assert cat.frame.points[8][1] > cat.frame.points[4][1] + 0.05 and abs(cat.tilted) < 0.01
    man = later(character("man"), 0.2).do("faints")
    man.rotate(np.pi / 2)
    later(man, 1.5)
    assert abs(man.tilted) > 1.5
