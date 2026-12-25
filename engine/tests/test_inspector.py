"""The inspector must catch bad layouts and stay quiet about good ones."""

import pytest
from clawkit import (
    BLUE, DOWN, GREEN, LEFT, RIGHT, UP, Axes, Circle, Cross, FunctionGraph, Line, MathTex, NumberPlane, Rectangle, Square, Text, ValueTracker,
    VGroup, bullets, config, set_shape, steps, text,
)
from worker.inspector import Inspector, find_problems


@pytest.fixture(autouse=True)
def setup(tmp_path):
    old, config.media_dir = config.media_dir, tmp_path
    set_shape()
    yield
    config.media_dir = old


class Fake:
    def __init__(self, *mobjects):
        self.mobjects = list(mobjects)


def kinds(*mobjects):
    return {key[0] for key in find_problems(Fake(*mobjects))}


@pytest.mark.parametrize("kind, make", [
    ("overlap", lambda: [Text("Hello there"), MathTex("a^2+b^2").shift(RIGHT * 0.5)]),
    ("overlap", lambda: [Text("2020"), Text("Idea").shift(DOWN * 0.35)]),
    ("off", lambda: [Text("Too far").shift(RIGHT * 7)]),
    ("off", lambda: [Square().shift(UP * 3.8)]),
    ("tiny", lambda: [Text("tiny note", font_size=10)]),
    ("leak", lambda: [Rectangle(width=2, height=1), Text("Much too long for this")]),
    ("hidden", lambda: [Text("secret"), Rectangle(width=5, height=2, fill_opacity=1)]),
    ("faint", lambda: [Rectangle(width=6, height=2, fill_opacity=0.9, fill_color=GREEN), Text("green", color=GREEN)]),
    ("faint", lambda: [Text("black on black", color="#101010")]),
    ("struck", lambda: [Line([-4, -2, 0], [4, 2, 0]), Text("on the line")]),
    ("struck", lambda: [FunctionGraph(lambda x: 0.4 * x), Text("on the curve")]),
    ("boxes", lambda: [Square(fill_opacity=1), Square(fill_opacity=1).shift(RIGHT)]),
])
def test_catches(kind, make):
    assert kind in kinds(*make())


@pytest.mark.parametrize("make", [
    lambda: [Text("Title").to_edge(UP), Text("Caption").to_edge(DOWN)],
    lambda: [Rectangle(width=6, height=2, fill_opacity=1, fill_color=BLUE), Text("Fits inside")],
    lambda: [NumberPlane(), Circle()],
    lambda: [Axes(x_range=[-3, 3, 1], y_range=[-2, 2, 1], axis_config={"include_numbers": True})],
    lambda: [Square(fill_opacity=1, side_length=4), Square(fill_opacity=1)],
    lambda: [Text("Hidden").set_opacity(0), Text("Shown")],
    lambda: [ValueTracker(50), Text("Shown")],
    lambda: [Rectangle(width=20, height=12, fill_opacity=1, fill_color=BLUE), Text("On a background")],
    lambda: [Rectangle(width=6, height=0.3, fill_opacity=1).rotate(0.3), Square(fill_opacity=1).shift(UP * 1.4)],
    lambda: [Line([-4, -2, 0], [4, 2, 0]), Text("above").shift(UP + LEFT)],
    lambda: [Line(LEFT * 4, RIGHT * 4), Circle(1, fill_opacity=1, fill_color=BLUE), Text("Fe")],
    lambda: [Text("crossed out"), Line([-1.8, 0, 0], [1.8, 0, 0])],
    lambda: [t := Text("wrong"), Cross(t)],
    lambda: [Text("dimmed").set_opacity(0.4)],
    lambda: [VGroup(Text("one"), Text("two")).arrange(DOWN)],
])
def test_accepts(make):
    assert kinds(*make()) == set()


@pytest.mark.parametrize("make, enough", [
    (lambda: text("Clouds"), False), (lambda: bullets(["one", "two"]), False),
    (lambda: steps(["one", "two"]), True), (lambda: MathTex("x^2"), True), (lambda: Line(), True),
])
def test_notices_videos_with_nothing_but_words(make, enough):
    inspector = Inspector("none")
    inspector.after(type("S", (), {"time": 5, "mobjects": [make()]})(), True)
    assert ("words" in [i["kind"] for i in inspector.report(5)]) != enough
