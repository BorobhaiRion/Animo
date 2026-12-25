"""Manim-Claw scene kit. ``from clawkit import *`` also gives you all of Manim."""

from manim import *  # noqa: F401,F403
from numpy import cos, exp, log, pi, sin, sqrt, tan  # noqa: F401 - models often write sin(x) without np

from . import formulas, pictures, theme
from .figures import StickFigure, jump, point_at, stick_figure, walk, wave
from .icons import fly, icon
from .layout import set_shape
from .parts import (
    Graph, ball, bars, box, bullets, compare, connect, cycle, fall, fit_main, fit_side, flow, formula, graph, inside, label, loop, pie, row, square_on, stack, steps,
    text, timeline,
)
from .pictures import picture
from .scene import ClawScene
from .things import atom, funnel, machine, outcomes, pairs, spin

formulas.install()
pictures.install()


def use_style(style: str) -> None:
    """Draw the next scene in another style. Scenes that import the colour names afterwards get the new ones."""
    theme.use(style)
    names = globals()
    names["BLUE"], names["YELLOW"], names["GREEN"], names["RED"], names["PURPLE"], names["ORANGE"] = theme.ACCENTS
    names["WHITE"] = theme.INK  # white lines on white paper would be invisible


use_style("night")
