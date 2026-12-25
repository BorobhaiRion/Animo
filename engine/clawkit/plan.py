"""Play a video plan written as data. Used by the "plan" method in the stage 1 comparison."""

from __future__ import annotations

import ast
import math

import numpy as np
from manim import (
    DOWN, PI, UP, Arrow, Circle, Create, Dot, FadeIn, GrowArrow, Rectangle, Rotate, Square, Triangle, ValueTracker, VGroup,
)

from . import parts, theme
from .scene import ClawScene

COLORS = dict(zip(("blue", "yellow", "green", "red", "purple", "orange"), theme.ACCENTS)) | {"white": theme.INK}
_FUNCTIONS = {n: getattr(np, n) for n in ("sin", "cos", "tan", "exp", "log", "sqrt", "abs")}
_NODES = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Call, ast.Name, ast.Load, ast.Constant, ast.operator, ast.unaryop)


class PlanError(ValueError):
    """The plan asks for something that cannot be done."""


def function_of_x(expression: str):
    """Turn "x**2 + 1" into a function without allowing any other code."""
    try:
        tree = ast.parse(expression.replace("^", "**"), mode="eval")
    except SyntaxError as error:
        raise PlanError(f"Cannot read the function {expression!r}: {error.msg}") from None
    for node in ast.walk(tree):
        known = not isinstance(node, ast.Name) or node.id in {*_FUNCTIONS, "x", "pi", "e"}
        if not isinstance(node, _NODES) or not known:
            raise PlanError(f"The function {expression!r} may only use x, numbers, + - * / ** and {', '.join(_FUNCTIONS)}.")
    code = compile(tree, "<function>", "eval")
    return lambda x: float(eval(code, {"__builtins__": {}}, {**_FUNCTIONS, "x": x, "pi": math.pi, "e": math.e}))  # noqa: S307


def _shape(spec: dict) -> VGroup:
    size, color = float(spec.get("size", 1)), COLORS.get(str(spec.get("color", "blue")).lower(), theme.ACCENTS[0])
    kind, name = spec.get("kind", "circle"), str(spec.get("label", ""))
    if kind == "box":
        return parts.box(name or " ", color, width=max(size, 1.5))
    style = {"color": color, "fill_opacity": 0.9, "stroke_width": 0}
    makers = {
        "circle": lambda: Circle(radius=size / 2, **style), "square": lambda: Square(size, **style),
        "rectangle": lambda: Rectangle(width=size, height=max(0.25, size / 24), **style),
        "triangle": lambda: Triangle(**style).set(width=size), "dot": lambda: Dot(radius=0.12, color=color),
    }
    if kind not in makers:
        raise PlanError(f"Unknown shape {kind!r}. Use circle, square, rectangle, triangle, dot or box.")
    group = VGroup(makers[kind]())
    if name:
        above = float((spec.get("at") or (0, 0))[1]) > 0
        group.add(parts.label(group[0], name, UP if above else DOWN))
    return group


class PlanScene(ClawScene):
    plan: dict = {}

    def construct(self) -> None:
        self.shapes: dict[str, VGroup] = {}
        self.graph = self.dot = self.line = None
        if title := self.plan.get("title"):
            self.title(title)
        steps = self.plan.get("steps") or []
        if not steps:
            raise PlanError("The plan has no steps.")
        for number, step in enumerate(steps, 1):
            action = getattr(self, f"do_{step.get('do')}", None)
            if action is None:
                raise PlanError(f"Step {number}: unknown step {step.get('do')!r}.")
            try:
                action(step)
            except PlanError as error:
                raise PlanError(f"Step {number}: {error}") from None
            except (KeyError, TypeError, IndexError) as error:
                raise PlanError(f"Step {number} ({step.get('do')}): missing or wrong value {error}") from None

    def _place(self, step: dict) -> np.ndarray:
        x, y = step
        return np.array([float(x), float(y), 0.0])

    def _find(self, name) -> VGroup:
        if name not in self.shapes:
            raise PlanError(f"No shape has the id {name!r}. Draw it first.")
        return self.shapes[name]

    def do_say(self, s):
        self.say(s["text"])

    def do_text(self, s):
        self.show(parts.text(s["text"]))

    def do_formula(self, s):
        latex = s["latex"] if isinstance(s["latex"], list) else [s["latex"]]
        mob = self.show(parts.formula(*latex))
        if isinstance(s.get("highlight"), int) and 0 <= s["highlight"] < len(mob):
            self.highlight(mob[s["highlight"]])

    def do_bullets(self, s):
        self.show(parts.bullets(s["items"]))

    def do_steps(self, s):
        self.show(parts.steps(s["items"]))

    def do_cycle(self, s):
        self.show(parts.cycle(s["items"]))

    def do_timeline(self, s):
        self.show(parts.timeline(s["events"]))

    def do_compare(self, s):
        self.show(parts.compare(s["left_title"], s["left"], s["right_title"], s["right"]))

    def do_bars(self, s):
        self.show(parts.bars(dict(zip(s["labels"], s["values"])), highlight=s.get("highlight")))

    def do_pie(self, s):
        self.show(parts.pie(dict(zip(s["labels"], s["values"]))))

    def do_graph(self, s):
        self.graph = self.show(parts.graph(function_of_x(s["function"]), tuple(s.get("x_range", (-5, 5)))[:2],
                                           x_label=s.get("x_label", ""), y_label=s.get("y_label", "")))
        self.dot = self.line = None
        if s.get("marks"):
            self.play(*(FadeIn(self.graph.dot(float(x))) for x in s["marks"]))

    def do_slide(self, s):
        if self.graph is None:
            raise PlanError("slide needs a graph before it.")
        x, g = ValueTracker(float(s["from"])), self.graph
        if self.dot is None:
            self.dot = g.dot(x.get_value())
            self.play(FadeIn(self.dot))
        moving = [self.dot.add_updater(lambda m: m.move_to(g.point(x.get_value())))]
        if s.get("tangent"):
            if self.line is None:
                self.line = g.tangent(x.get_value())
                self.play(Create(self.line))
            moving.append(self.line.add_updater(lambda m: m.become(g.tangent(x.get_value()))))
        self.play(x.animate.set_value(float(s["to"])), run_time=2.5)
        for mob in moving:
            mob.clear_updaters()

    def do_draw(self, s):
        new = VGroup()
        for spec in s["shapes"]:
            mob = _shape(spec)
            mob.shift(self._place(spec.get("at", (0, 0))) - mob[0].get_center())
            if not s.get("add"):
                self.shapes = {} if not new else self.shapes
            self.shapes[spec.get("id", spec.get("label", ""))] = mob
            new.add(mob)
        if s.get("add"):
            self.play(*(FadeIn(m) for m in new))
        else:
            self.show(new)

    def do_move(self, s):
        mob = self._find(s["id"])
        self.play(mob.animate.shift(self._place(s["to"]) - mob[0].get_center()), run_time=1.5)

    def do_orbit(self, s):
        mob, center = self._find(s["id"]), self._find(s["around"])
        self.play(Rotate(mob, 2 * PI * float(s.get("turns", 1)), about_point=center[0].get_center()), run_time=3)

    def do_arrow(self, s):
        a, b = self._find(s["from"]), self._find(s["to"])
        arrow = Arrow(a[0].get_center(), b[0].get_center(), buff=max(a[0].width, b[0].width) / 2 + 0.1, color=theme.MUTED)
        self.play(GrowArrow(arrow))
        if s.get("label"):
            self.play(FadeIn(parts.label(arrow, s["label"], UP)))

    def do_highlight(self, s):
        self.highlight(self._find(s["id"]))
