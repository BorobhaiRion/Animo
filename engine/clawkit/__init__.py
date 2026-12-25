"""Manim-Claw scene kit. ``from clawkit import *`` also gives you all of Manim."""

from manim import *  # noqa: F401,F403
from numpy import cos, exp, log, pi, sin, sqrt, tan  # noqa: F401 - models often write sin(x) without np

from . import formulas, pictures, theme
from .figures import StickFigure, jump, point_at, stick_figure, walk, wave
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

BLUE, YELLOW, GREEN, RED, PURPLE, ORANGE = theme.ACCENTS
