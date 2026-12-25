"""Colours and text sizes. Sizes are chosen to stay readable on a phone.

A style is a set of colours that belong together. ``use`` switches all of them at once, so the
same scene can be drawn in any style.
"""

from manim import ManimColor

STYLES = {  # background, words, quiet lines, panels, six accents: blue, yellow, green, red, purple, orange
    "night": ("#101418", "#F4F1EA", "#9AA5B1", "#1E262E", ("#58C4DD", "#FFC857", "#83C167", "#FC6255", "#B189C6", "#F0AC5F")),
    "paper": ("#F6F8FB", "#17324D", "#5C7186", "#FDFEFF", ("#1B76A0", "#A86A00", "#35803A", "#C43D2D", "#7B4FA3", "#B65A14")),
    "chalkboard": ("#1F3D34", "#F3F7EE", "#A9C2B5", "#2A4D42", ("#8FD3E8", "#FFE08A", "#A8DC8C", "#FF9E8F", "#D3B2EC", "#FFC58A")),
    "blueprint": ("#123B6D", "#F2F7FF", "#9DBBDD", "#1B4B85", ("#7FD6FF", "#FFD75E", "#8BE28B", "#FF9A8A", "#D0B3FF", "#FFBE7A")),
}

FONT = "Segoe UI"
TITLE = 46
BODY = 34
SMALL = 26
MIN_READABLE = 20


def use(style: str) -> None:
    global BACKGROUND, INK, MUTED, PANEL, ACCENTS, STYLE
    background, ink, muted, panel, accents = STYLES[style]
    STYLE = style
    BACKGROUND, INK, MUTED, PANEL = (ManimColor(c) for c in (background, ink, muted, panel))
    ACCENTS = [ManimColor(c) for c in accents]


def is_light() -> bool:
    return STYLE == "paper"


use("night")
