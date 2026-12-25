"""ClawScene keeps the screen tidy and notices accidents."""

import pytest
from clawkit import (
    DOWN, GREEN, LEFT, RED, RIGHT, UP, Circle, ClawScene, Create, Dot, FadeIn, GrowFromEdge, Line, Rotate, Square, VGroup, ball, bars, bullets,
    config, fall, flow, graph, label, loop, pairs, set_shape, steps,
)
from worker.inspector import Inspector, find_problems


def run(tmp_path, body):
    class Video(ClawScene):
        def construct(self):
            body(self)

    old = config.media_dir
    config.media_dir, config.dry_run, config.frame_rate, config.disable_caching = tmp_path, True, 4, True
    config.verbosity = "ERROR"
    set_shape(fps=4)
    try:
        scene = Video()
        scene.render()
        return scene
    finally:
        config.media_dir, config.dry_run = old, False


def visible(scene):  # Manim keeps empty placeholder objects after every wait
    return [m for m in scene.mobjects if m.family_members_with_points()]


def names(scene):
    return sorted(type(m).__name__ for m in visible(scene))


def test_show_replaces_the_old_picture_and_its_extras(tmp_path):
    def body(s):
        s.show(Circle())
        s.play(FadeIn(Dot(color=RED)))  # an extra drawn on top of the circle
        s.show(Square())
    assert names(run(tmp_path, body)) == ["Square"]


def test_left_and_right_stay_together(tmp_path):
    scene = run(tmp_path, lambda s: (s.show(Circle(), "left"), s.show(Square(), "right")))
    assert names(scene) == ["Circle", "Square"]


def test_wipe_keeps_only_the_title(tmp_path):
    scene = run(tmp_path, lambda s: (s.title("Title"), s.say("Caption"), s.show(Circle()), s.wipe()))
    assert visible(scene) == [scene._title]


def test_captions_stay_long_enough_to_read(tmp_path):
    scene = run(tmp_path, lambda s: (s.say("one two three four five six seven eight nine ten"), s.say("next")))
    assert scene.time > 0.5 + 3 + 0.5


def test_notices_objects_that_come_back_after_being_cleared(tmp_path):
    def body(s):
        dot = Dot()
        s.show(VGroup(Circle(), dot))
        s.show(Square())
        s.play(Rotate(dot, 1))
    assert "appears alone" in run(tmp_path, body).claw_notes[0]


def test_showing_something_again_is_fine(tmp_path):
    def body(s):
        circle = Circle()
        s.show(circle)
        s.show(Square())
        s.show(circle)
        s.play(circle.animate.set_color(RED))
    assert run(tmp_path, body).claw_notes == []


def test_unknown_area_is_explained(tmp_path):
    with pytest.raises(ValueError, match='"main", "left" or "right"'):
        run(tmp_path, lambda s: s.show(Circle(), "upstairs"))


def test_inspector_reports_stale_objects(tmp_path):
    inspector = Inspector("none")
    scene = type("S", (), {"time": 5, "mobjects": [Circle()], "claw_notes": ["note"]})()
    inspector.after(scene, True)
    assert "note" in [i["message"] for i in inspector.report(5)]


def moments(monkeypatch, tmp_path, body):
    """When each picture left the screen, and when each caption arrived."""
    log, real = [], ClawScene.play

    def play(self, *animations, **kwargs):
        start = self.time
        real(self, *animations, **kwargs)
        log.extend((type(a).__name__, type(a.mobject).__name__, start, self.time - kwargs.get("run_time", 1)) for a in animations if hasattr(a, "mobject"))

    monkeypatch.setattr(ClawScene, "play", play)
    return run(tmp_path, body), log


def test_a_picture_stays_until_its_caption_was_read(monkeypatch, tmp_path):
    def body(s):
        s.show(Circle())
        s.say("one two three four five six seven eight nine ten")
        s.caption_at = s.time
        s.show(Square())
    scene, log = moments(monkeypatch, tmp_path, body)
    left = next(end for kind, mob, _, end in log if (kind, mob) == ("FadeOut", "Circle"))
    assert left >= scene.caption_at + 2.9


def test_words_in_a_picture_can_be_read_before_it_leaves(monkeypatch, tmp_path):
    def body(s):
        s.show(bullets(["one two three four", "five six seven eight"]))
        s.shown_at = s.time
        s.show(Square())
    scene, log = moments(monkeypatch, tmp_path, body)
    left = next(end for kind, mob, _, end in log if (kind, mob) == ("FadeOut", "VGroup"))
    assert left >= scene.shown_at + 1.9


class SaysFirst(ClawScene):
    def construct(self):
        self.say("one two three four five six seven eight nine ten")
        self.show(Circle())
        self.say("eleven")
        self.show(Square())


class SaysAfter(ClawScene):
    def construct(self):
        self.say("Welcome")
        self.show(Circle())
        self.say("This is a circle")


def test_knows_whether_captions_come_before_or_after_their_picture():
    assert SaysFirst()._says_first() and not SaysAfter()._says_first()


def test_a_highlight_goes_around_the_number_on_a_bar(tmp_path):
    def body(s):
        chart = bars({"Mon": 20, "Tue": 50})
        s.show(chart)
        s.framed = s._with_neighbours(chart.columns[1])
        s.expected = chart.amounts[1]
    scene = run(tmp_path, body)
    assert scene.expected in scene.framed.get_family()


def test_say_reads_the_words_of_a_box(tmp_path):
    def body(s):
        for stage in s.show(steps(["Evaporation", "Rain"])):
            s.say(stage)
    assert run(tmp_path, body)._caption.text.replace(" ", "") == "Rain"


def test_say_explains_that_a_circle_has_no_words(tmp_path):
    with pytest.raises(ValueError, match="needs words, not a Circle"):
        run(tmp_path, lambda s: s.say(Circle()))


def test_drawing_something_twice_does_not_make_it_flicker(tmp_path):
    def body(s):
        g = s.show(graph(lambda x: x, x_label="time", y_label="price"))
        places = [m.get_center() for m in g.submobjects]
        before = s.time
        s.play(Create(g))
        assert s.time == before
        assert all((a == b.get_center()).all() for a, b in zip(places, g.submobjects))
        s.play(Create(g.add_curve(lambda x: 1)))  # this one really is new
        assert s.time == before + 1
    run(tmp_path, body)


def test_notices_a_movement_of_zero(tmp_path):
    def body(s):
        ground, stone = Line(LEFT, RIGHT).shift(DOWN * 2), ball("", 0.5)
        s.show(VGroup(ground, stone))
        s.play(stone.animate.shift(DOWN * ground.height))
        s.play(fall(stone, ground))
        s.landed = abs(stone.get_bottom()[1] - ground.get_top()[1])
    scene = run(tmp_path, body)
    assert scene.landed < 1e-6
    assert [n[:35] for n in scene.claw_notes] == [".animate.shift(...) moves a Worded b"[:35]]


def test_a_dot_or_label_joins_its_picture(tmp_path):
    def body(s):
        g = s.show(graph(lambda x: x, x_range=(0, 5)))
        dot = s.show(g.dot(2))
        s.show(label(dot, "E", UP))
    assert {"Axes", "Dot", "Text"} <= set(names(run(tmp_path, body)))


def test_many_small_steps_are_quick(tmp_path):
    def body(s):
        cells = s.show(steps(["a", "b"]))
        s.say("Now")
        start = s.time
        for i in range(20):
            s.play(cells[i % 2].animate.set_fill([RED, GREEN][i % 3 % 2], 0.9))
        s.used = s.time - start
        s.play(cells[0].animate.shift(UP), run_time=2)
        s.slow = s.time - start - s.used
    scene = run(tmp_path, body)
    assert 9 < scene.used < 13 and scene.slow == pytest.approx(2)


def test_something_flows_around_a_loop(tmp_path):
    def body(s):
        circuit = s.show(loop(["Battery", "Bulb"]))
        s.play(flow(circuit), run_time=2)
        s.left = len(s.mobjects)
    scene = run(tmp_path, body)
    assert not [m for m in visible(scene) if isinstance(m, Dot)] and find_problems(scene) == {}


def test_something_new_waits_until_the_caption_was_read(tmp_path):
    def body(s):
        s.say("Two bars that grow one after the other")
        s.show(Square())  # nothing to look at yet, so no waiting
        s.early = s.time
        s.say("one two three four five six seven eight nine ten")
        s.said = s.time
        s.play(GrowFromEdge(Circle().shift(RIGHT * 3), DOWN))
        s.late = s.time
    scene = run(tmp_path, body)
    assert scene.early < 2 and scene.late - scene.said > 3.9


def test_notices_a_picture_that_is_only_half_shown(tmp_path):
    def half(s):
        rows = pairs([("A", "T"), ("G", "C")])
        s.play(FadeIn(rows[0].left))
        s.play(FadeIn(rows[1].right))

    def whole(s):
        rows = pairs([("A", "T"), ("G", "C")])
        for row in rows:
            s.play(FadeIn(row.left), FadeIn(row.link), FadeIn(row.right))
        s.show(steps(["one", "two"]))
        pairs([("never", "used")])  # made but not shown at all is harmless
    notes = run(tmp_path, half).claw_notes
    assert len(notes) == 1 and '"T", "G"' in notes[0]
    assert run(tmp_path, whole).claw_notes == []
