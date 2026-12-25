"""Corrections made without the model."""

import pytest
from generator.mend import mend


def test_a_variable_may_not_hide_the_function_it_comes_from():
    code = '''# 1. Water → sky
def construct(self):
    é, steps = 1, steps(["a", "b"])  # steps
    self.show(steps)
    for step in steps:
        self.say(step)
    self.play(FadeOut(steps), FadeIn(steps[0]))'''
    fixed = mend(code)
    assert fixed == code.replace("é, steps =", "é, steps_picture =").replace("show(steps)", "show(steps_picture)") \
        .replace("in steps:", "in steps_picture:").replace("FadeOut(steps)", "FadeOut(steps_picture)").replace("steps[0]", "steps_picture[0]")


def test_it_really_runs():
    space = {}
    exec(mend("def f():\n    row = row(1, 2)\n    return row, [row for _ in row(3)]"), {"row": lambda *a: list(a)}, space)
    assert space["f"]() == ([1, 2], [[1, 2]])


@pytest.mark.parametrize("code", [
    "def f():\n    chart = bars({})\n    return chart",
    "def f(row):\n    row = row(1)\n    return row",
    "def f():\n    row = lambda x: x\n    row = row(1)\n    return row",
    "def f():\n    steps = [1]\n    return steps",
    "def f(:\n",
])
def test_correct_code_is_not_touched(code):
    assert mend(code) == code


def test_forgotten_animations_are_played():
    code = """class Video(ClawScene):
    def construct(self):
        # 1. naïve
        self.play(dot.animate.shift(UP))
        self.boxes[0].animate.set_fill(RED,
                                       0.9)  # done
        for n in range(3):
            if n: dots[n].animate.shift(UP)
        x = dot.animate.shift(UP)"""
    assert mend(code) == code.replace("self.boxes[0].animate", "self.play(self.boxes[0].animate").replace("0.9)", "0.9))") \
        .replace("dots[n].animate.shift(UP)", "self.play(dots[n].animate.shift(UP), run_time=0.25)")


def test_class_names_get_their_capital_letter():
    assert mend("def f():\n    arrow = arrow()\n    return row(text('a'), circle(), arrow)") == \
        "def f():\n    arrow_picture = Arrow()\n    return row(text('a'), Circle(), arrow_picture)"
    own = "def dot(x):\n    return x\n\ndef f(line):\n    return dot(line(1))"
    assert mend(own) == own


def test_a_variable_made_inside_a_call_is_kept():
    code = "def f(self):\n    self.play(FadeIn(bee = icon('bee', height = 2).shift(UP)), run_time=2)\n    self.play(bee.animate.shift(LEFT))"
    assert mend(code) == code.replace("bee = icon", "bee := icon")
    fine = "def f(self):\n    color = pick()\n    return box('a', color=color), graph(name=str(1))"
    assert mend(fine) == fine
