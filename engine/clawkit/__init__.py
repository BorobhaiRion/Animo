"""Manim-Claw scene kit. ``from clawkit import *`` also gives you all of Manim."""

from manim import *  # noqa: F401,F403
from numpy import cos, exp, log, pi, sin, sqrt, tan  # noqa: F401 - models often write sin(x) without np

from . import formulas, pictures, theme
from .cast import act, character
from .figures import StickFigure, jump, point_at, stick_figure, walk, wave
from .icons import fly, icon
from .layout import set_shape
from .parts import (
    Graph, ball, bars, box, bullets, clock, compare, connect, cycle, equal_parts, fall, fit_main, fit_side, flow, formula, graph, grid, inside, label, loop, pie, points, row, square_on, stack, steps,
    text, timeline,
)
from .pictures import picture
from .scene import ClawScene
from .explain import barrier, forces, mix, race, way, zoom
from .free import FreeScene, Triangle, crowd, draw, face, ground, grow, hop, paint, shake, stream, waves
from .numbers import groups, table, trend
from .story import story
from .world import world
from .works import round_trip, two_sides
from .things import atom, funnel, machine, outcomes, pairs, spin

# Everyday colours that Manim does not have. Drawings of real things need them.
BROWN, CYAN, SKY, NAVY, SILVER, BEIGE, LIME, TURQUOISE = (ManimColor(c) for c in (  # noqa: F405
    "#9A6840", "#4FC3D9", "#8CCBEA", "#2F5589", "#B8C0C8", "#E6D3B3", "#9CCC3C", "#3DB8A5"))

formulas.install()
pictures.install()


def use_style(style: str) -> None:
    """Draw the next scene in another style. Scenes that import the colour names afterwards get the new ones."""
    theme.use(style)
    names = globals()
    names["BLUE"], names["YELLOW"], names["GREEN"], names["RED"], names["PURPLE"], names["ORANGE"] = theme.ACCENTS
    names["WHITE"] = theme.INK  # white lines on white paper would be invisible


use_style("night")
