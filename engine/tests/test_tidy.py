"""Labels must find a free place by themselves, and harmless mistakes must not end a video."""

import pytest
from clawkit import (
    DOWN, RIGHT, UP, Circle, Dot, FadeIn, Rectangle, Text, VGroup, Write, bars, box, config, graph, label, set_shape, text,
)
from test_scene import run
from worker.inspector import find_problems


@pytest.fixture(autouse=True)
def media(tmp_path):
    old, config.media_dir = config.media_dir, tmp_path
    set_shape()
    yield
    config.media_dir = old


def test_labels_avoid_the_axis_numbers(tmp_path):
    # This exact scene cost the 8B model three failed repairs in the first pilot.
    def body(s):
        g = s.show(graph(lambda x: x**2 - 4, x_range=(-3, 3), y_range=(-5, 5)))
        s.play(FadeIn(VGroup(g.dot(-2), g.dot(2), label(g.point(-2), "-2", DOWN), label(g.point(2), "2", DOWN))))
    assert find_problems(run(tmp_path, body)) == {}


def test_a_label_moves_as_little_as_needed(tmp_path):
    def body(s):
        s.show(Text("fixed"))
        s.new = Text("new").shift(DOWN * 0.3)
        s.before = s.new.get_center()
        s.play(Write(s.new))
    scene = run(tmp_path, body)
    assert 0 < abs(scene.new.get_center() - scene.before).max() < 1


def test_free_labels_and_text_in_boxes_stay_put(tmp_path):
    def body(s):
        s.a, s.b = Text("free").shift(UP * 2), box("inside").shift(DOWN)
        s.places = s.a.get_center(), s.b.label.get_center()
        s.play(FadeIn(s.a), FadeIn(s.b))
    scene = run(tmp_path, body)
    assert (scene.a.get_center() == scene.places[0]).all() and (scene.b.label.get_center() == scene.places[1]).all()


def test_a_label_that_leaves_the_screen_comes_back(tmp_path):
    scene = run(tmp_path, lambda s: s.play(FadeIn(Text("edge").shift(RIGHT * 6.6))))
    assert find_problems(scene) == {}


def test_unknown_style_options_are_ignored(tmp_path):
    def body(s):
        g = s.show(graph(lambda x: x, stroke_width=4, color="#FF0000"), run_time=2)
        s.play(FadeIn(g.add_curve(lambda x: -x, stroke_width=4)))
        s.say("caption", font_size=30)
        s.show(text("words", font_size=40, weight="BOLD"))
        s.show(bars({"a": 1}, bar_width=0.4))
    run(tmp_path, body)


def test_show_accepts_common_variations(tmp_path):
    def body(s):
        s.show(Circle(), Rectangle())
        s.show([Circle(), Text("a").shift(UP * 2)])
        s.show(Circle(), "center")
        s.play(Text("not an animation").shift(UP * 2))
    run(tmp_path, body)


def test_labels_stay_away_from_the_title_and_leave_with_their_picture(tmp_path):
    # From the "one half is two quarters" test: a label stuck to the title and never left.
    def body(s):
        s.title("Half and quarters")
        circle = Circle(radius=4)
        s.show(circle)
        s.tag = label(circle, "one half", UP)
        s.play(FadeIn(s.tag))
        s.gap = s._title.get_bottom()[1] - s.tag.get_top()[1]
        s.show(Rectangle())
        s.left = s.tag in s.mobjects
    scene = run(tmp_path, body)
    assert scene.gap > 0.15 and not scene.left


def test_a_half_replaces_a_full_picture_but_not_the_other_half(tmp_path):
    def body(s):
        s.show(Circle(radius=3))
        s.show(Rectangle(), "left")
        s.first = [type(m).__name__ for m in s._drawn()]
        s.show(Circle(), "right")
        s.second = sorted(type(m).__name__ for m in s._drawn())
    scene = run(tmp_path, body)
    assert scene.first == ["Rectangle"] and scene.second == ["Circle", "Rectangle"]


def test_animating_a_box_keeps_its_text_in_front(tmp_path):
    from clawkit import GREEN, LaggedStart

    def body(s):
        cells = VGroup(box("one"), box("two")).arrange(RIGHT)
        s.show(cells)
        s.play(LaggedStart(*[c.frame.animate.set_fill(GREEN, 0.9) for c in cells]))
    assert find_problems(run(tmp_path, body)) == {}


def test_a_filled_box_may_sit_on_the_edge_of_another(tmp_path):
    def body(s):
        pipe = Rectangle(width=8, height=3)
        s.show(VGroup(pipe, box("Boiler").move_to(pipe.get_left())))
    assert find_problems(run(tmp_path, body)) == {}


def test_labels_do_not_sit_on_lines(tmp_path):
    # From "Why is the sky blue?": a label was written across the light rays.
    from clawkit import LEFT, Line
    from clawkit.geometry import collide_line, items_on

    def body(s):
        s.rays = VGroup(*[Line(LEFT * 3, RIGHT * 3).shift(UP * (0.4 - 0.2 * i)) for i in range(5)])
        s.show(s.rays)
        s.tag = label(s.rays[-1], "blue", UP)
        s.play(FadeIn(s.tag))
    scene = run(tmp_path, body)
    assert not any(collide_line(ray, items_on([scene.tag])[0]) for ray in items_on([scene.rays]))


def test_a_label_without_room_goes_to_another_side_of_its_own_object(tmp_path):
    def body(s):
        near, far = Dot(RIGHT * 1.2), Dot(RIGHT * 2.1)
        s.show(VGroup(Circle(1.2), Circle(2.1), near, far))
        s.names = VGroup(label(near, "Phobos", RIGHT), label(far, "Deimos", RIGHT))
        s.gaps = lambda: [((n.get_center() - d.get_center())[:2] ** 2).sum() for n in s.names for d in (near, far)]
        s.play(FadeIn(s.names))
    scene = run(tmp_path, body)
    assert find_problems(scene) == {}
    own_near, near_to_far, far_to_near, own_far = scene.gaps()
    assert own_near < near_to_far and own_far < far_to_near
