"""Photos inside shapes, and stick figures that move and talk."""

import numpy as np
import pytest
from clawkit import (
    DOWN, LEFT, PI, RIGHT, UP, Circle, Create, Square, VGroup, box, config, jump, picture, pictures, point_at, row, set_shape, stick_figure,
    walk, wave,
)
from clawkit.layout import regions
from PIL import Image
from test_scene import run
from worker.inspector import find_problems


@pytest.fixture(autouse=True)
def files(tmp_path):
    old, config.media_dir = config.media_dir, tmp_path
    set_shape()
    photo = Image.new("RGB", (400, 200), (255, 0, 0))
    photo.paste((0, 0, 255), (200, 0, 400, 200))  # left half red, right half blue
    photo.save(tmp_path / "photo.png")
    pictures.use({"Me": tmp_path / "photo.png", "logo": tmp_path / "photo.png"})
    yield
    pictures.use({})
    config.media_dir = old


def drawn(mob):
    """The colour of the picture at a place in the scene."""
    from manim import Camera
    camera = Camera(pixel_width=480, pixel_height=270, frame_width=16, frame_height=9, background_color="#000000")
    camera.capture_mobjects([mob])
    pixels = camera.pixel_array
    return lambda x, y: tuple(int(v) for v in pixels[int((4.5 - y) * 30), int((x + 8) * 30)][:3])


RED, BLUE = (255, 0, 0), (0, 0, 255)


def test_a_picture_keeps_its_proportions_and_colours():
    logo = picture("logo", height=2)
    assert logo.width == pytest.approx(4)
    at = drawn(logo)
    assert at(-1, 0) == RED and at(1, 0) == BLUE and at(3, 0) == (0, 0, 0)


@pytest.mark.parametrize("change, place, color", [
    (lambda m: m.shift(RIGHT * 3), (2, 0), RED), (lambda m: m.scale(2), (-3, 1.5), RED), (lambda m: m.rotate(PI), (-1, 0), BLUE),
    (lambda m: m.rotate(PI / 2), (0, 1), BLUE), (lambda m: m.flip(), (-1, 0), BLUE), (lambda m: VGroup(m, Circle()).copy().scale(0.5), (-0.7, 0.3), RED),
    (lambda m: m.set_opacity(0.5), (-1, 0), (127, 0, 0)),
])
def test_a_picture_follows_every_change_of_its_shape(change, place, color):
    logo = picture("logo", height=2)
    result = change(logo)
    assert np.allclose(drawn(result if isinstance(result, VGroup) else logo)(*place), color, atol=2)


def test_a_wrong_name_lists_the_right_ones():
    with pytest.raises(ValueError, match='no picture named "cat".*"me", "logo"'):
        picture("cat")


def test_a_person_gets_the_photo_as_a_head_and_everyone_else_a_drawn_face():
    assert pictures.has_picture(stick_figure("me")) and pictures.has_picture(stick_figure("ME"))
    assert not pictures.has_picture(stick_figure("Ana")) and not pictures.has_picture(stick_figure())


def played(animation, alpha=1.0):
    animation.begin()
    animation.interpolate(alpha)
    return animation.mobject


def test_walking_keeps_the_feet_on_the_ground():
    person = stick_figure("me").shift(LEFT * 3)
    ground, size, x = person.feet[1], person.size, person.feet[0]
    act = walk(person, RIGHT * 4)
    act.begin()
    for alpha in np.linspace(0, 1, 23):
        act.interpolate(alpha)
        assert person.get_bottom()[1] == pytest.approx(ground, abs=0.02) and person.size == pytest.approx(size)
    assert person.feet[0] == pytest.approx(x + 4)


def test_walking_to_something_stops_next_to_it():
    person, thing = stick_figure().shift(LEFT * 5), Square().shift(RIGHT * 3)
    played(walk(person, thing))
    assert 0.2 < thing.get_left()[0] - person.get_right()[0] < 0.6


@pytest.mark.parametrize("act", [wave, jump])
def test_a_person_ends_as_it_began(act):
    person = stick_figure("me").scale(0.8).shift(UP)
    before = person.copy()
    animation = act(person)
    middle = played(animation, 0.5).copy()
    animation.interpolate(1)
    assert np.allclose(person.get_all_points(), before.get_all_points(), atol=1e-6)
    assert not np.allclose(middle.get_all_points(), before.get_all_points(), atol=0.05)


def test_pointing_reaches_towards_the_thing():
    person, thing = stick_figure(), Square().shift(RIGHT * 4 + UP)
    played(point_at(person, thing))
    assert person.limbs["right_arm"].get_end()[0] > person.get_center()[0] + 0.7


def test_only_people_can_walk_and_talk(tmp_path):
    with pytest.raises(ValueError, match="Only a stick_figure"):
        walk(Square(), RIGHT)
    with pytest.raises(ValueError, match="Only a stick_figure"):
        run(tmp_path, lambda s: s.talk(Square(), "Hi"))


@pytest.mark.parametrize("shape", ["16:9", "9:16", "1:1"])
def test_a_talk_is_tidy(tmp_path, monkeypatch, shape):
    import test_scene
    monkeypatch.setattr(test_scene, "set_shape", lambda **_: set_shape(shape, fps=4))
    bubbles = []

    def body(s):
        me, friend = stick_figure("me"), stick_figure("Leo")
        s.title("Two friends")
        s.show(row(me, friend, gap=5))
        assert find_problems(s) == {}
        for who, words in ((me, "Hello!"), (friend, "Why does it get dark at night, and where does the Sun go?"), (me, "It is still there.")):
            bubbles.append(s.talk(who, words))
            assert find_problems(s) == {}, words
            assert abs(who.get_bottom()[1] - regions()["main"].bottom) < 0.05
        head = me.head[0].get_center()
        gap = bubbles[-1].get_center() - head
        s.play(jump(me))
        assert np.allclose(bubbles[-1].get_center() - me.head[0].get_center(), gap, atol=1e-3)  # it moves with the head
        s.play(walk(me, RIGHT * 0.5))
        s.gone = bubbles[-1] not in s.mobjects
    assert run(tmp_path, body).gone


@pytest.mark.parametrize("shape", ["16:9", "9:16"])
def test_a_person_steps_aside_and_presents(tmp_path, monkeypatch, shape):
    import test_scene
    monkeypatch.setattr(test_scene, "set_shape", lambda **_: set_shape(shape, fps=4))

    def body(s):
        me = s.show(stick_figure("me"))
        s.talk(me, "Look at this")
        for thing in (Circle(), box("Second")):
            s.show(thing)
            assert me in s.mobjects and regions()["left"].contains(me.get_center()) and regions()["right"].contains(thing.get_center())
        s.play(wave(me))
        s.show(Square(), "main")
        assert me not in s.mobjects
        s.done = True
    scene = run(tmp_path, body)
    assert scene.done and scene.claw_notes == []


def test_photos_fade_in_instead_of_being_drawn(tmp_path):
    def body(s):
        s.play(Create(picture("logo")))
        s.show(VGroup(stick_figure("me"), box("hi").shift(DOWN)))
    run(tmp_path, body)
