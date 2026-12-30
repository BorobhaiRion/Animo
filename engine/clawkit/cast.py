"""People, animals and birds that really move: they walk, run, jump, wave, talk, sleep and show what they feel.

Every character is worked out from numbers. A pose says how each arm, leg, eyebrow and tail stands, so any pose can flow into any other.
A small invisible frame moves along with the drawing. So a character can be placed, scaled, tilted or squashed like any other Manim shape, and still move its legs.
"""

from __future__ import annotations

import math
import re

import numpy as np
from manim import Animation, ManimColor, VGroup, VMobject, interpolate_color, linear, smooth

from . import theme
from .tidy import forgiving

# Limbs: angles of the upper and the lower half in degrees. 0 hangs down, 90 points to the right, 180 points up.
# An animal uses the arms as its front legs and the legs as its back legs.
REST = {
    "turn": 0.0, "lean": 0.0, "lift": 0.0, "tilt": 0.0, "neck": 0.0, "tail": 0.0, "wing": 0.0, "lie": 0.0,
    "la0": -16.0, "la1": -6.0, "ra0": 16.0, "ra1": 6.0, "ll0": -3.0, "ll1": -2.0, "rl0": 3.0, "rl1": 2.0,
    "smile": 0.5, "open": 0.0, "brow": 0.0, "up": 0.0, "lid": 1.0, "wide": 1.0, "lookx": 0.0, "looky": 0.0,
}
FEELS = {
    "calm": {}, "happy": {"smile": 1.0, "open": 0.55, "up": 0.3}, "sad": {"smile": -0.9, "brow": -1.0, "up": 0.3, "lid": 0.8, "looky": -0.6, "tilt": 6},
    "scared": {"smile": -0.6, "open": 0.7, "brow": -0.8, "up": 1.0, "wide": 1.25}, "angry": {"smile": -0.8, "brow": 1.0, "up": -0.5, "lid": 0.85},
    "surprised": {"smile": 0.0, "open": 0.9, "up": 1.2, "wide": 1.25}, "proud": {"smile": 0.9, "up": 0.4, "lid": 0.75, "tilt": -7}, "in love": {"smile": 1.0, "open": 0.3, "up": 0.6, "wide": 1.15},
    "sleepy": {"smile": 0.1, "lid": 0.0, "tilt": 9}, "deadpan": {"smile": 0.0, "lid": 0.7},
}
_DARK, _WHITE, _RED = ManimColor("#2B2233"), ManimColor("#FFFFFF"), ManimColor("#A3283C")


# -- outlines ------------------------------------------------------------------------------

def _through(points, closed: bool = True) -> np.ndarray:
    """A smooth closed line through some points, as the curves that Manim draws."""
    p = np.asarray(points, dtype=float)[:, :2]
    before, after = np.roll(p, 1, 0), np.roll(p, -1, 0)
    pull = (after - before) / 6
    out = np.zeros((4 * len(p), 3))
    out[0::4, :2], out[1::4, :2], out[2::4, :2], out[3::4, :2] = p, p + pull, after - np.roll(pull, -1, 0), after
    return out


def _corners(points) -> np.ndarray:
    p = np.asarray(points, dtype=float)[:, :2]
    after = np.roll(p, -1, 0)
    out = np.zeros((4 * len(p), 3))
    for i in range(4):
        out[i::4, :2] = p + (after - p) * i / 3
    return out


def _oval(middle, wide: float, tall: float | None = None, angle: float = 0.0) -> np.ndarray:
    a = np.linspace(0, 2 * np.pi, 8, endpoint=False)
    x, y = wide * np.cos(a), (wide if tall is None else tall) * np.sin(a)
    c, s = math.cos(angle), math.sin(angle)
    return _through(np.column_stack([middle[0] + x * c - y * s, middle[1] + x * s + y * c]))


def _hose(points, radii) -> np.ndarray:
    """A soft tube along some points: an arm, a leg, a neck or a tail."""
    p, r = np.asarray(points, dtype=float)[:, :2], np.asarray(radii, dtype=float)
    way = np.gradient(p, axis=0)
    way /= np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-9)
    side = np.column_stack([-way[:, 1], way[:, 0]]) * r[:, None]
    end = lambda i, s: p[i] + s * way[i] * r[i]  # noqa: E731
    return _through([*(p + side), end(-1, 1), *(p - side)[::-1], end(0, -1)])


def _bend(a, b, c, n: int = 7) -> np.ndarray:
    """From a to c around the joint b, without a sharp corner."""
    a, b, c = (np.asarray(x, dtype=float)[:2] for x in (a, b, c))
    t = np.linspace(0, 1, n)[:, None]
    sharp = np.where(t < 0.5, a + (b - a) * 2 * t, b + (c - b) * (2 * t - 1))
    round_ = (1 - t) ** 2 * a + 2 * t * (1 - t) * (2 * b - (a + c) / 2) + t ** 2 * c
    return 0.45 * sharp + 0.55 * round_


def _way(angle: float) -> np.ndarray:
    a = math.radians(angle)
    return np.array([math.sin(a), -math.cos(a)])


def _shade(color, much: float = 0.22) -> ManimColor:
    return interpolate_color(ManimColor(color), _DARK, much)


def _light(color, much: float = 0.5) -> ManimColor:
    return interpolate_color(ManimColor(color), _WHITE, much)


class _Head:
    """Places things on a head that is tilted and turned."""

    def __init__(self, middle, tilt: float, size: float = 1.0):
        a = -math.radians(tilt)
        self.m, self.c, self.s, self.size, self.a = np.asarray(middle, dtype=float), math.cos(a), math.sin(a), size, a

    def __call__(self, x: float, y: float) -> np.ndarray:
        x, y = x * self.size, y * self.size
        return self.m + np.array([x * self.c - y * self.s, x * self.s + y * self.c])

    def oval(self, x, y, wide, tall=None, angle: float = 0.0):
        return _oval(self(x, y), wide * self.size, (wide if tall is None else tall) * self.size, self.a + angle)

    def line(self, points, thick: float):
        return _hose([self(*p) for p in points], [thick * self.size] * len(points))

    def blob(self, points):
        return _through([self(*p) for p in points])

    def shape(self, points):
        return _corners([self(*p) for p in points])


def _eye(h: _Head, x: float, y: float, p: dict, size: float = 1.0, side: int = 1, lash=_DARK) -> list:
    """The white, the pupil with its light, the lid and the eyebrow."""
    wide, lid = 0.115 * size * p["wide"], max(0.0, min(1.0, p["lid"]))
    tall = 0.15 * size * p["wide"] * max(lid, 0.02)
    px, py = x + 0.045 * size * p["lookx"], y + 0.05 * size * p["looky"] * lid
    dark = 0.075 * size
    brow = y + 0.235 * size + 0.05 * size * p["up"]
    slope = 0.075 * size * p["brow"] * side  # the inner ends go down when angry, and up when sad
    return [("eye", _WHITE, h.oval(x, y, wide, tall)), ("eye", _DARK, h.oval(px, py, dark, min(dark * 1.12, tall * 0.92))), ("eye", _WHITE, h.oval(px + 0.025 * size, py + 0.035 * size * lid, 0.024 * size, min(0.024 * size, tall * 0.3))),
            ("eye", lash, h.line([(x + 1.04 * wide * math.cos(v), y + 1.03 * tall * math.sin(v) - 0.03 * size * (1 - lid) * math.sin(v)) for v in np.linspace(2.75, 0.39, 6)], 0.016 * size)),
            ("brow", lash, h.line([(x - 0.11 * size, brow + slope), (x, brow + 0.02 * size), (x + 0.11 * size, brow - slope)], 0.026 * size))]


def _mouth(h: _Head, x: float, y: float, p: dict, wide: float = 0.17) -> list:
    smile, gap = p["smile"], max(0.0, p["open"])
    w = wide * (1 - 0.35 * gap * (1 - abs(smile)))
    up = 0.55 * w * smile
    top = [(x - w, y + up), (x - w / 2, y + up * 0.18), (x, y - up * 0.12), (x + w / 2, y + up * 0.18), (x + w, y + up)]
    deep = 0.028 + 0.2 * gap * wide / 0.17
    low = [(x + w * 0.62, y + up * 0.1 - deep * 0.75), (x, y - up * 0.28 - deep), (x - w * 0.62, y + up * 0.1 - deep * 0.75)]
    return [("mouth", _RED if gap > 0.12 else _DARK, h.blob(top + low))]


# -- people --------------------------------------------------------------------------------

_SKIN = ("#F2C39B", "#C98B5E", "#8D5A3B", "#E8B088", "#FFD9B8")
_HAIR = ("#4A2F27", "#23202B", "#8A4B2A", "#D9A441", "#5B3A2E")
_PERSON = {"leg": 1.0, "head": 1.0, "top": "#2F80ED", "low": "#34495E", "shoe": "#2B2233", "hair": None, "style": "short", "skirt": False, "coat": None, "hat": None, "beard": None, "glasses": False, "skin": None, "apron": None}
_WHO = {
    "person": {}, "man": {"top": "#2F80ED"}, "woman": {"style": "long", "top": "#E6397C", "low": "#5B3FA0"}, "boy": {"leg": 0.68, "head": 1.06, "top": "#F2994A", "low": "#2D6A8E"},
    "girl": {"leg": 0.68, "head": 1.06, "style": "tails", "top": "#F2C230", "skirt": True, "low": "#E6397C"}, "baby": {"leg": 0.42, "head": 1.15, "style": "tuft", "top": "#8FD3F4", "low": "#8FD3F4", "shoe": "#8FD3F4"},
    "grandpa": {"style": "bald", "hair": "#E4E4EA", "beard": "#E4E4EA", "glasses": True, "top": "#7A9E7E", "low": "#6B5B4B"}, "grandma": {"style": "bun", "hair": "#E4E4EA", "glasses": True, "top": "#9B6BB3", "skirt": True, "low": "#7A4E94"},
    "doctor": {"coat": "#FFFFFF", "top": "#4FB3BF", "style": "short"}, "nurse": {"style": "bun", "top": "#4FB3BF", "low": "#4FB3BF"}, "scientist": {"coat": "#FFFFFF", "top": "#8E6BD8", "style": "wild", "glasses": True, "hair": "#C9CBD6"},
    "teacher": {"style": "bun", "glasses": True, "top": "#C0563F", "skirt": True, "low": "#3E4A61"}, "student": {"leg": 0.85, "top": "#27AE60", "style": "short"}, "farmer": {"hat": "straw", "top": "#C0392B", "apron": "#3C6E9F", "low": "#3C6E9F"},
    "cook": {"hat": "chef", "top": "#FFFFFF", "low": "#4B5563", "apron": "#F4F1EA"}, "worker": {"hat": "helmet", "top": "#F2994A", "low": "#34567A"}, "police": {"hat": "cap", "top": "#2F4F9E", "low": "#22335F"}, "firefighter": {"hat": "fire", "top": "#C23B22", "low": "#7A2A1C"},
    "king": {"hat": "crown", "coat": "#9B2C4A", "top": "#F2C230", "beard": "#8A4B2A", "low": "#5B3FA0"}, "queen": {"hat": "crown", "style": "long", "top": "#9B2C9B", "skirt": True, "low": "#7A1F7A"}, "thief": {"hat": "beanie", "top": "#4B5563", "low": "#2B2F3A", "beard": "#3A3F4B"},
    "wizard": {"hat": "wizard", "coat": "#4A3FA0", "top": "#6A5BD0", "beard": "#EDEDF3", "hair": "#EDEDF3"}, "caveman": {"style": "wild", "beard": "#4A2F27", "top": "#B5793C", "skirt": True, "low": "#B5793C", "shoe": "skin"},
    "athlete": {"top": "#EB5757", "low": "#FFFFFF", "hat": "band"}, "businessman": {"coat": "#3E4A61", "top": "#F4F6FA", "low": "#3E4A61"},
}


def _hat(kind: str, h: _Head, t: float) -> list:
    d = 0.05 * t
    if kind == "crown":
        return [("hat", ManimColor("#F5B921"), h.shape([(-0.4, 0.36), (-0.46, 0.8), (-0.24, 0.62), (0, 0.9), (0.24, 0.62), (0.46, 0.8), (0.4, 0.36)])), *(("hat", ManimColor(c), h.oval(x, 0.47, 0.05)) for x, c in ((-0.22, "#E6397C"), (0, "#2F80ED"), (0.22, "#E6397C")))]
    if kind == "chef":
        return [("hat", _WHITE, h.oval(-0.25, 0.78, 0.24)), ("hat", _WHITE, h.oval(0.25, 0.78, 0.24)), ("hat", _WHITE, h.oval(0, 0.9, 0.28)), ("hat", ManimColor("#E9EBF2"), h.shape([(-0.4, 0.34), (-0.4, 0.68), (0.4, 0.68), (0.4, 0.34)]))]
    if kind == "wizard":
        return [("hat", ManimColor("#4A3FA0"), h.blob([(-0.44, 0.32), (-0.2, 0.9), (0.02, 1.42), (0.22, 0.9), (0.44, 0.32), (0, 0.28)])), ("hat", ManimColor("#3A3180"), h.oval(d, 0.33, 0.74, 0.1)), ("hat", ManimColor("#F5B921"), h.oval(0.02, 0.72, 0.07))]
    if kind == "band":
        return [("hat", _WHITE, h.line([(-0.5, 0.24), (-0.25, 0.32), (0, 0.34), (0.25, 0.32), (0.5, 0.24)], 0.045))]
    dome, brim = {"helmet": ("#F5C518", "#E0AE0B"), "fire": ("#D7352A", "#B3241B"), "cap": ("#2F4F9E", "#1E2B55"), "straw": ("#E8C36A", "#D9AE4B"), "beanie": ("#3A3F4B", "#2B2F3A")}[kind]
    top = 0.82 if kind != "beanie" else 0.72
    out = [("hat", ManimColor(dome), h.blob([(-0.54, 0.24), (-0.46, 0.6), (-0.2, top), (0.2, top), (0.46, 0.6), (0.54, 0.24), (0, 0.2)]))]
    if kind == "straw":
        out.append(("hat", ManimColor(brim), h.oval(d, 0.3, 0.86, 0.12)))
    elif kind == "beanie":
        out.append(("hat", ManimColor(brim), h.line([(-0.53, 0.24), (0, 0.29), (0.53, 0.24)], 0.085)))
    else:
        out.append(("hat", ManimColor(brim), h.oval(0.24 * t, 0.26, 0.6, 0.07)))
    if kind in ("cap", "fire"):
        out.append(("hat", ManimColor("#F5B921"), h.oval(0.2 * t, 0.5, 0.085)))
    return out


def _person(k: dict, p: dict) -> list:
    t, side = p["turn"], 1 - 0.5 * abs(p["turn"])
    skin, hair = ManimColor(k["skin"]), ManimColor(k["hair"])
    top, low = ManimColor(k["coat"] or k["top"]), ManimColor(k["low"])
    shoe = skin if k["shoe"] == "skin" else ManimColor(k["shoe"])
    half, foot = 0.5 * k["leg"], 0.09
    chain = {s: (half * _way(p[f"{s}0"]), half * _way(p[f"{s}0"]) + half * _way(p[f"{s}1"])) for s in ("ll", "rl")}
    hip = np.array([0.0, foot + p["lift"] + max(0.05, *(-c[1][1] for c in chain.values()))])
    a = math.radians(p["lean"])
    up, right = np.array([math.sin(a), math.cos(a)]), np.array([math.cos(a), -math.sin(a)])
    long = 0.98 * (0.86 if k["leg"] < 0.8 else 1)
    neck = hip + up * long
    at = lambda x, y: hip + right * x + up * y * long  # noqa: E731
    out = []

    def arm(s: str, x: float, color) -> list:
        start = at(x, 0.84)
        elbow = start + 0.4 * _way(p[f"{s}0"] + p["lean"] * 0.5)
        hand = elbow + 0.38 * _way(p[f"{s}1"] + p["lean"] * 0.5)
        line = _bend(start, elbow, hand)
        return [("top", color, _hose(line, np.linspace(0.135, 0.105, len(line)))), ("skin", skin if color is top else _shade(skin, 0.1), _oval(hand + 0.05 * (hand - elbow) / 0.38, 0.118))]

    def leg(s: str, x: float, color) -> list:
        start = hip + right * x + np.array([0, 0.04])
        knee, ankle = (start + c for c in chain[s])
        line = _bend(start, knee, ankle)
        toe = np.clip((1 if s == "rl" else -1) * (1 - abs(t)) * 0.5 + t, -1, 1) * 0.1
        swing = math.radians(np.clip(p[f"{s}1"] * 0.8, -50, 50))
        return [("low", skin if k["skirt"] else color, _hose(line, np.linspace(0.165, 0.115, len(line)))), ("shoe", shoe, _oval(ankle + np.array([toe, -0.01]), 0.19, 0.105, swing))]

    head = _Head(neck + 0.5 * up * k["head"], p["tilt"] + p["lean"] * 0.4, k["head"])
    # behind everything: long hair, and the arm and the leg on the other side
    if k["style"] == "long":
        out.append(("hair", _shade(hair, 0.12), head.blob([(-0.57, 0.1), (-0.4, 0.5), (0, 0.62), (0.4, 0.5), (0.57, 0.1), (0.6, -0.45), (0.4, -0.72), (0, -0.66), (-0.4, -0.72), (-0.6, -0.45)])))
    if k["style"] == "tails":
        out += [("hair", _shade(hair, 0.12), head.blob([(s * 0.46, 0.18), (s * 0.72, 0.2), (s * 0.84, -0.12), (s * 0.72, -0.46), (s * 0.58, -0.16)])) for s in (-1, 1)]
    out += arm("ra", 0.33 * side, _shade(top, 0.14)) + leg("rl", 0.17 * side, _shade(low, 0.14)) + leg("ll", -0.17 * side, low)
    w = 0.38 * (1 - 0.16 * abs(t))
    out.append(("skin", _shade(skin, 0.12), _hose([neck - 0.12 * up, neck + 0.12 * up], [0.12, 0.12])))
    body = [at(-w * 0.72, 0.98), at(0, 1.0), at(w * 0.72, 0.98), at(w, 0.8), at(w * 0.92, 0.4), at(w * 0.95, -0.02), at(0, -0.1), at(-w * 0.95, -0.02), at(-w * 0.92, 0.4), at(-w, 0.8)]
    out.append(("top", top, _through(body)))
    if k["coat"]:
        x = 0.12 * t
        out.append(("shirt", ManimColor(k["top"]), _through([at(x - 0.15, 0.97), at(x + 0.15, 0.97), at(x + 0.1, 0.5), at(x + 0.05, 0.02), at(x - 0.05, 0.02), at(x - 0.1, 0.5)])))
        swing = 0.05 * math.sin(math.radians(p["ll0"] * 3))
        out.append(("top", top, _corners([at(-w * 0.95, 0.12), at(x - 0.04, 0.1), at(x - 0.1 + swing, -0.42), at(-w * 1.12 + swing, -0.42)])))
        out.append(("top", top, _corners([at(w * 0.95, 0.12), at(x + 0.04, 0.1), at(x + 0.1 + swing, -0.42), at(w * 1.12 + swing, -0.42)])))
    if k["skirt"]:
        sway = 0.06 * math.sin(math.radians(p["ll0"] * 3))
        out.append(("low", low, _through([at(-w * 0.86, 0.16), at(0, 0.18), at(w * 0.86, 0.16), at(w * 1.25 + sway, -0.2), at(w * 1.45 + sway, -0.4), at(sway, -0.45), at(-w * 1.45 + sway, -0.4), at(-w * 1.25 + sway, -0.2)])))
    if k["apron"]:
        x, e = 0.1 * t, ManimColor(k["apron"])
        out.append(("apron", e, _through([at(x - 0.17, 0.72), at(x + 0.17, 0.72), at(x + 0.25, 0.35), at(x + 0.27, -0.06), at(x - 0.27, -0.06), at(x - 0.25, 0.35)])))
    out += arm("la", -0.33 * side, top)
    # the head
    out += [("skin", _shade(skin, 0.1), head.oval(s * 0.49 - 0.07 * t, -0.02, 0.1, 0.12)) for s in (-1, 1)]
    out.append(("skin", skin, head.oval(0, 0, 0.5, 0.49)))
    f = 0.17 * t
    if k["beard"]:
        out.append(("beard", ManimColor(k["beard"]), head.blob([(-0.49, -0.02), (-0.3 + f, -0.13), (f, -0.12), (0.3 + f, -0.13), (0.49, -0.02), (0.42, -0.36), (0.2, -0.6), (0, -0.66), (-0.2, -0.6), (-0.42, -0.36)])))
    else:
        out += [("cheek", interpolate_color(skin, ManimColor("#F0606C"), 0.35), head.oval(f + s * 0.29, -0.13, 0.075, 0.055)) for s in (-1, 1)]
    out += _eye(head, f - 0.18, 0.04, p, 1, -1) + _eye(head, f + 0.18, 0.04, p, 1, 1)
    out.append(("skin", _shade(skin, 0.16), head.oval(f * 1.35, -0.08, 0.05, 0.042)))
    out += _mouth(head, f, -0.24, p)
    if k["glasses"]:
        for s in (-1, 1):
            ring = [(f + s * 0.18 + 0.165 * math.cos(v), 0.04 + 0.175 * math.sin(v)) for v in np.linspace(0, 1.94 * np.pi, 13)]
            out.append(("glasses", _DARK, head.line(ring, 0.014)))
    style = k["style"]
    if style in ("short", "long", "bun", "tails", "wild"):
        low_ = 0.3 if style != "long" else 0.27
        out.append(("hair", hair, head.blob([(-0.53, 0.02), (-0.52, 0.28), (-0.32, 0.52), (0, 0.6), (0.32, 0.52), (0.52, 0.28), (0.53, 0.02), (0.44, 0.2), (0.24 + f, low_), (f * 1.2 - 0.04, low_ + 0.07), (-0.22 + f, low_ - 0.02), (-0.44, 0.2)])))
    if style == "bun":
        out.append(("hair", hair, head.oval(-0.1 * t, 0.7, 0.2, 0.18)))
    if style == "wild":
        out += [("hair", hair, head.oval(0.56 * math.cos(v), 0.12 + 0.5 * math.sin(v), 0.17)) for v in np.linspace(0.05, np.pi - 0.05, 7)]
    if style == "bald":
        out += [("hair", hair, head.oval(s * 0.49, 0.1, 0.1, 0.17)) for s in (-1, 1)]
    if style == "tuft":
        out.append(("hair", hair, head.line([(-0.02, 0.46), (0.02, 0.6), (0.12, 0.62), (0.1, 0.53)], 0.03)))
    if k["hat"]:
        out += _hat(k["hat"], head, t)
    return out


# -- animals on four legs ------------------------------------------------------------------

_BEAST = {"leg": 0.7, "thick": 0.11, "long": 1.1, "fat": 0.36, "neck": 0.42, "rise": 45, "head": 0.36, "nose": 0.2, "ear": "point", "tail": "thin", "fur": "#C98B5E", "belly": None, "paw": None, "snout": None, "mark": None, "mark_color": "#4A2F27", "mane": None, "horn": None, "tip": "#2B2233"}
_BEASTS = {
    "dog": {"ear": "flop", "tail": "up", "fur": "#C68642", "snout": "#F0D9B5", "nose": 0.24, "mark": "spot", "mark_color": "#8A5528"}, "cat": {"tail": "long", "fur": "#F2A03D", "snout": "#FFF1DC", "nose": 0.12, "leg": 0.58, "fat": 0.29, "thick": 0.09, "mark": "stripes", "mark_color": "#D07A1E", "tip": "#E77A8D"},
    "fox": {"tail": "bush", "fur": "#E8702A", "snout": "#FFF3E6", "nose": 0.26, "paw": "#3A2A2A", "fat": 0.29}, "wolf": {"tail": "bush", "fur": "#7C8594", "snout": "#D5DAE2", "nose": 0.27, "leg": 0.8}, "horse": {"leg": 1.15, "long": 1.35, "fat": 0.4, "neck": 0.85, "rise": 58, "nose": 0.36, "tail": "hair", "fur": "#9A5B33", "mane": "#3D2417", "paw": "#3D2417", "head": 0.31},
    "donkey": {"leg": 0.95, "long": 1.25, "fat": 0.38, "neck": 0.65, "rise": 55, "nose": 0.34, "ear": "long", "tail": "hair", "fur": "#8C8A90", "mane": "#4B4950", "snout": "#DAD8DC", "head": 0.32}, "zebra": {"leg": 1.0, "long": 1.3, "fat": 0.4, "neck": 0.75, "rise": 58, "nose": 0.34, "tail": "hair", "fur": "#F6F6F8", "mane": "#23202B", "mark": "stripes", "mark_color": "#23202B", "snout": "#4A4650", "head": 0.31},
    "cow": {"leg": 0.8, "long": 1.45, "fat": 0.48, "neck": 0.45, "rise": 38, "nose": 0.27, "ear": "side", "tail": "hair", "fur": "#FAFAFA", "mark": "patches", "mark_color": "#33303B", "snout": "#F2A9B0", "horn": "small", "paw": "#33303B", "head": 0.38, "tip": "#C76A78"},
    "pig": {"leg": 0.42, "thick": 0.12, "long": 1.15, "fat": 0.47, "neck": 0.32, "rise": 28, "nose": 0.14, "ear": "small", "tail": "curl", "fur": "#F5A3B5", "snout": "#EE8297", "tip": "#B24F66", "paw": "#C9637B", "head": 0.42}, "sheep": {"leg": 0.55, "long": 1.05, "fat": 0.42, "neck": 0.42, "rise": 35, "nose": 0.2, "ear": "side", "tail": "short", "fur": "#3F3A45", "mark": "wool", "mark_color": "#F7F4EC", "head": 0.33, "tip": "#C98B98"},
    "goat": {"leg": 0.75, "long": 1.05, "fat": 0.35, "neck": 0.55, "rise": 55, "nose": 0.27, "ear": "side", "tail": "short", "fur": "#EFE6D6", "horn": "long", "mane": None, "paw": "#5B4A3E"}, "lion": {"leg": 0.72, "long": 1.25, "fat": 0.37, "nose": 0.23, "ear": "round", "tail": "hair", "fur": "#E3A83F", "mark": "mane", "mark_color": "#A85A1E", "mane": None, "snout": "#F8E0B0", "head": 0.4},
    "tiger": {"leg": 0.7, "long": 1.3, "fat": 0.38, "nose": 0.22, "ear": "round", "tail": "long", "fur": "#F08A24", "mark": "stripes", "mark_color": "#2B2233", "snout": "#FFF6E8", "head": 0.4}, "bear": {"leg": 0.6, "thick": 0.17, "long": 1.2, "fat": 0.52, "neck": 0.4, "rise": 32, "nose": 0.24, "ear": "round", "tail": "short", "fur": "#7A4B2C", "snout": "#C9996B", "head": 0.44},
    "mouse": {"leg": 0.3, "thick": 0.07, "long": 0.7, "fat": 0.34, "neck": 0.3, "rise": 25, "nose": 0.22, "ear": "big", "tail": "long", "fur": "#A7A9B4", "tip": "#E77A8D", "head": 0.36, "belly": "#D7D8DF"}, "rabbit": {"leg": 0.36, "thick": 0.1, "long": 0.68, "fat": 0.36, "neck": 0.42, "rise": 48, "nose": 0.14, "ear": "tall", "tail": "puff", "fur": "#D9C3A9", "snout": "#FFF6EA", "tip": "#E77A8D"},
    "elephant": {"leg": 0.72, "thick": 0.2, "long": 1.4, "fat": 0.62, "neck": 0.42, "rise": 30, "nose": 0.0, "ear": "huge", "tail": "hair", "fur": "#8E9BAE", "horn": "trunk", "head": 0.5}, "giraffe": {"leg": 1.2, "long": 1.05, "fat": 0.36, "neck": 1.75, "rise": 68, "nose": 0.28, "ear": "side", "tail": "hair", "fur": "#F2C14E", "mark": "patches", "mark_color": "#B5722C", "horn": "knobs", "head": 0.29},
    "deer": {"leg": 1.0, "thick": 0.08, "long": 1.05, "fat": 0.32, "neck": 0.7, "rise": 60, "nose": 0.26, "ear": "side", "tail": "short", "fur": "#B5743F", "snout": "#EFD9BD", "horn": "antlers", "head": 0.3, "mark": "dots", "mark_color": "#F3DDBD"}, "camel": {"leg": 1.1, "long": 1.3, "fat": 0.4, "neck": 0.95, "rise": 50, "nose": 0.3, "ear": "round", "tail": "hair", "fur": "#D2A35F", "mark": "hump", "mark_color": "#C08F4B", "head": 0.3},
}


def _beast(k: dict, p: dict) -> list:
    fur, far = ManimColor(k["fur"]), _shade(k["fur"], 0.2)
    snout, mark, tip = ManimColor(k["snout"] or _light(fur, 0.35)), ManimColor(k["mark_color"]), ManimColor(k["tip"])
    lie = p["lie"]
    half = 0.5 * k["leg"] * (1 - 0.72 * lie)
    legs = {}
    # At rest the legs of an animal stand straight. The small angles of a person's arms and legs would look like a stool.
    for s, x in (("ra", 0.42), ("rl", -0.3), ("la", 0.32), ("ll", -0.42)):
        zero = REST[f"{s}0"], REST[f"{s}1"]
        first, second = p[f"{s}0"] - zero[0], p[f"{s}1"] - zero[1]
        knee = half * _way(first + 50 * lie)
        legs[s] = x, knee, knee + half * _way(second + 88 * lie)
    a = math.radians(p["lean"])
    ground = 0.07
    stands = max(-end[1] - x * k["long"] * math.sin(a) for x, _, end in legs.values())
    middle = np.array([0.0, ground + p["lift"] + stands + k["fat"] * 0.55])
    along, up = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
    at = lambda x, y: middle + along * x * k["long"] + up * y * k["fat"]  # noqa: E731
    out: list = []

    def leg(s: str, color) -> None:
        x, knee, end = legs[s]
        start = at(x, -0.45)
        line = _bend(start, start + knee, start + end - 0.75 * k["thick"] * _way(0))
        out.append(("fur", color, _hose([at(x, 0.0), *line], [k["thick"] * 1.7, *np.linspace(k["thick"] * 1.45, k["thick"] * 0.95, len(line))])))
        out.append(("paw", ManimColor(k["paw"]) if k["paw"] else _light(color, 0.2) if k["mark"] != "wool" else color, _oval(start + end + np.array([0.05, -0.01]), k["thick"] * 1.35, 0.075)))

    root, wag = at(-0.56, 0.45), p["tail"]
    bends = {"thin": (-70, 18, 0.7), "up": (-150, 14, 0.62), "long": (-125, 24, 1.0), "bush": (-95, 14, 0.85), "hair": (-28, -4, 0.6), "curl": (-110, 95, 0.42), "short": (-60, 0, 0.18), "puff": (-90, 0, 0.1)}
    angle, bend, reach = bends[k["tail"]]
    line = [root]
    for i in range(6):
        line.append(line[-1] + reach / 6 * _way(angle - bend * i * (1 if k["tail"] != "long" else math.cos(i * 0.9)) + wag * (0.4 + 0.12 * i)))
    fat = {"bush": [0.05, 0.11, 0.17, 0.2, 0.18, 0.12, 0.04], "hair": [0.04, 0.04, 0.035, 0.05, 0.08, 0.08, 0.03] if not k["mane"] else [0.05, 0.08, 0.1, 0.11, 0.1, 0.08, 0.03], "short": [0.09] * 7, "puff": [0.14] * 7}.get(k["tail"], [0.055] * 7)
    out.append(("mane" if k["tail"] == "hair" else "fur", ManimColor(k["mane"]) if k["mane"] else mark if k["tail"] == "hair" and k["mark"] in ("mane", "patches") else _light(fur, 0.6) if k["tail"] == "puff" else mark if k["mark"] == "wool" else fur, _hose(line, fat)))
    if k["tail"] == "bush":
        out.append(("snout", snout, _hose(line[4:], [0.15, 0.11, 0.04])))
    leg("ra", far)
    leg("rl", far)
    rise = math.radians(k["rise"] + p["neck"]) + a
    base = at(0.42, 0.2)
    top = base + k["neck"] * np.array([math.cos(rise), math.sin(rise)])
    head = _Head(top + np.array([k["head"] * 0.35, k["head"] * 0.3]), p["tilt"] + p["neck"] * -0.35, k["head"] / 0.36)
    ears = {"small": [(-0.16, 0.22), (-0.2, 0.47), (0.02, 0.42), (0.06, 0.3)], "point": [(-0.13, 0.2), (-0.16, 0.6), (0.12, 0.3)], "flop": [(-0.06, 0.3), (-0.3, 0.28), (-0.42, -0.1), (-0.26, -0.26), (-0.12, 0.02)], "round": [(-0.24, 0.2), (-0.3, 0.42), (-0.14, 0.52), (0.0, 0.4), (-0.04, 0.24)], "side": [(-0.12, 0.2), (-0.36, 0.34), (-0.5, 0.18), (-0.3, 0.1)],
            "long": [(-0.14, 0.24), (-0.3, 0.62), (-0.2, 0.86), (-0.04, 0.6), (0.02, 0.28)], "tall": [(-0.14, 0.24), (-0.26, 0.68), (-0.16, 1.0), (-0.02, 0.7), (0.02, 0.28)], "big": [(-0.12, 0.12), (-0.44, 0.24), (-0.5, 0.58), (-0.2, 0.7), (0.04, 0.44)], "huge": [(-0.02, 0.3), (-0.42, 0.42), (-0.7, 0.1), (-0.6, -0.36), (-0.26, -0.42), (-0.06, -0.1)]}[k["ear"]]
    flap = 0.02 * p["tail"] / 10
    ear = lambda dx: (head.shape if k["ear"] == "point" else head.blob)([(x + dx, y + flap * (y > 0.4)) for x, y in ears])  # noqa: E731
    if k["ear"] != "huge":
        out.append(("ear", far, ear(0.18 if k["ear"] != "flop" else 0.1)))
    if k["mark"] == "mane":
        out += [("mane", mark, head.oval(-0.06 + 0.4 * math.cos(v), 0.02 + 0.42 * math.sin(v), 0.2)) for v in np.linspace(0, 2 * np.pi, 11, endpoint=False)]
        out.append(("mane", mark, head.oval(-0.06, 0.0, 0.46)))
    neck = [base - 0.12 * along, (base + top) / 2, top + np.array([k["head"] * 0.15, k["head"] * 0.1])]
    thick = k["fat"] * 0.72, k["fat"] * 0.55 if k["neck"] > 0.6 else k["head"] * 0.75, k["head"] * 0.62
    body = [at(x, y) for x, y in ((-0.6, 0.25), (-0.5, 0.8), (-0.2, 0.92), (0.15, 0.9), (0.45, 0.95), (0.62, 0.45), (0.6, -0.25), (0.35, -0.85), (0, -0.85), (-0.35, -0.75), (-0.56, -0.4))]
    if k["mark"] == "hump":
        out.append(("fur", mark, _through([at(-0.36, 0.7), at(-0.14, 1.7), at(0.04, 1.75), at(0.24, 0.7)])))
    if k["mane"]:
        side = np.array([-math.sin(rise), math.cos(rise)])
        out.append(("mane", ManimColor(k["mane"]), _hose([base + side * k["fat"] * 0.5 - 0.1 * along, (base + top) / 2 + side * k["fat"] * 0.5, top + side * k["head"] * 0.75, head(0.06, 0.4)], [0.07, 0.13, 0.13, 0.07])))
    out.append(("fur", fur, _through(body)))
    if k["mark"] == "wool":
        for i, v in enumerate(np.linspace(0, 2 * np.pi, 13, endpoint=False)):
            out.append(("wool", mark if i % 2 else _shade(mark, 0.05), _oval(at(0.02 + 0.5 * math.cos(v), 0.08 + 0.8 * math.sin(v)), 0.21)))
        out.append(("wool", mark, _through([at(x * 0.95, y * 0.95) for x, y in ((-0.6, 0.25), (-0.5, 0.8), (-0.2, 0.92), (0.15, 0.9), (0.45, 0.95), (0.62, 0.45), (0.6, -0.25), (0.35, -0.85), (0, -0.85), (-0.35, -0.75), (-0.56, -0.4))])))
    out.append(("fur", fur, _hose(neck, thick)))
    if k["belly"]:
        out.append(("belly", ManimColor(k["belly"]), _through([at(-0.35, -0.45), at(0, -0.35), at(0.38, -0.45), at(0.3, -0.8), at(0, -0.83), at(-0.3, -0.72)])))
    if k["mark"] == "stripes":
        for x in (-0.44, -0.22, 0.0, 0.22):
            out.append(("mark", mark, _hose([at(x - 0.02, 0.86), at(x + 0.03, 0.55), at(x, 0.2)], [0.055, 0.045, 0.012])))
        if k["neck"] > 0.6:
            for s in (0.25, 0.5, 0.75):
                q, side = base + (top - base) * s, np.array([-math.sin(rise), math.cos(rise)])
                out.append(("mark", mark, _hose([q + side * 0.17, q + side * 0.02, q - side * 0.1], [0.04, 0.035, 0.012])))
    if k["mark"] in ("patches", "dots", "spot"):
        spots = {"spot": [(-0.2, 0.42, 0.24, 0.17)], "dots": [(x, y, 0.045, 0.045) for x, y in ((-0.4, 0.5), (-0.25, 0.2), (-0.1, 0.55), (0.08, 0.25), (0.22, 0.55))], "patches": [(-0.36, 0.4, 0.2, 0.16), (0.0, 0.05, 0.22, 0.15), (0.3, 0.5, 0.15, 0.13)]}[k["mark"]]
        out += [("mark", mark, _oval(at(x, y), w, h, 0.3)) for x, y, w, h in spots]
        if k["neck"] > 1.2:
            out += [("mark", mark, _oval(base + (top - base) * s, 0.09, 0.11, rise)) for s in (0.2, 0.42, 0.62, 0.82)]
    leg("ll", fur)
    leg("la", fur)
    # the head: horns, the head itself, the nose, one big eye, and the ear on this side
    if k["horn"] in ("small", "long", "knobs"):
        high, back = {"small": (0.55, 0.02), "long": (0.78, -0.32), "knobs": (0.6, 0.0)}[k["horn"]]
        for dx in (0.12, -0.04):
            out.append(("horn", ManimColor("#E9DDC4") if k["horn"] != "knobs" else mark, head.line([(dx, 0.25), (dx + back * 0.4, (0.25 + high) / 2 + 0.05), (dx + back, high)], 0.045)))
    if k["horn"] == "antlers":
        for dx in (0.12, -0.05):
            for path in ([(dx, 0.28), (dx - 0.1, 0.6), (dx - 0.02, 0.95)], [(dx - 0.09, 0.55), (dx + 0.08, 0.7), (dx + 0.14, 0.86)], [(dx - 0.08, 0.7), (dx - 0.26, 0.8), (dx - 0.28, 0.95)]):
                out.append(("horn", ManimColor("#8C6239"), head.line(path, 0.03)))
    out.append(("fur", fur, head.oval(0, 0, 0.37, 0.35)))
    n = k["nose"] / (k["head"] / 0.36)
    if k["horn"] == "trunk":
        curl = p["neck"] * 0.6 + p["tail"] * 0.5
        points = [head(0.2, -0.02)]
        for i in range(7):
            points.append(points[-1] + 0.14 * _way(62 - 13 * i + curl * i * 0.35 + (0 if i < 4 else 22 * (i - 3))))
        out.append(("horn", ManimColor("#FBF6E8"), head.line([(0.2, -0.16), (0.36, -0.28), (0.52, -0.26)], 0.04)))
        out.append(("fur", _light(fur, 0.08), _hose(points, np.linspace(0.17, 0.075, len(points)))))
        out += _mouth(head, 0.14, -0.24, p, 0.09)
    else:
        out.append(("snout", snout if k["snout"] else _light(fur, 0.12), head.blob([(0.02, 0.02), (0.2 + n * 0.5, 0.05), (0.3 + n, 0.0), (0.34 + n, -0.12), (0.26 + n, -0.24), (0.1 + n * 0.4, -0.29), (-0.04, -0.22)])))
        out += _mouth(head, 0.16 + n * 0.72, -0.17, p, 0.085 + n * 0.12)
        out.append(("nose", tip, head.oval(0.3 + n, -0.02, 0.06, 0.05)))
    out += _eye(head, 0.1, 0.1, p, 0.86, 1)
    out.append(("ear", _shade(fur, 0.1) if k["ear"] in ("flop", "huge") else fur, ear(0.0)))
    if k["ear"] in ("point", "tall", "big", "round", "long"):
        inner = np.mean(ears, axis=0)
        out.append(("inner", ManimColor("#F2A7B0"), (head.shape if k["ear"] == "point" else head.blob)([tuple(inner + (np.array(e) - inner) * 0.55) for e in ears])))
    return out


# -- birds ---------------------------------------------------------------------------------

_BIRD = {"leg": 0.32, "fur": "#3D9BE9", "belly": "#EAF5FF", "beak": "#F5A623", "size": 0.5, "neck": 0.0, "crest": None, "tail": 0.42, "bill": 0.2, "stand": 25, "head": 0.3, "face": None}
_BIRDS = {
    "bird": {}, "duck": {"fur": "#F6D34A", "belly": "#FBE68A", "beak": "#F08A24", "neck": 0.12, "tail": 0.22, "bill": 0.24, "stand": 8}, "chicken": {"fur": "#FBFAF5", "belly": "#FFFFFF", "crest": "#E0393E", "tail": 0.34, "stand": 22, "neck": 0.1}, "rooster": {"fur": "#B5522B", "belly": "#E08A3C", "crest": "#E0393E", "tail": 0.55, "stand": 28, "neck": 0.12},
    "eagle": {"fur": "#5B4030", "belly": "#73513D", "face": "#FAFAFA", "bill": 0.22, "tail": 0.45, "stand": 38}, "owl": {"fur": "#8A6A4A", "belly": "#E5D3B8", "bill": 0.1, "tail": 0.2, "stand": 68, "head": 0.38}, "penguin": {"fur": "#2B3242", "belly": "#FFFFFF", "leg": 0.1, "stand": 80, "tail": 0.12, "bill": 0.16, "face": None}, "parrot": {"fur": "#E0393E", "belly": "#F5B921", "tail": 0.65, "bill": 0.15, "stand": 50, "beak": "#3A3F4B"},
    "dove": {"fur": "#F4F6FA", "belly": "#FFFFFF", "beak": "#E7A0A8"}, "crow": {"fur": "#2E2F3E", "belly": "#45465A", "beak": "#4B4D5C"}, "baby-chick": {"fur": "#FBDB4B", "belly": "#FDEB94", "tail": 0.1, "leg": 0.2, "bill": 0.12, "head": 0.36, "size": 0.4, "stand": 20},
}


def _bird(k: dict, p: dict) -> list:
    fur, belly, beak = ManimColor(k["fur"]), ManimColor(k["belly"]), ManimColor(k["beak"])
    fly, r = min(1.0, max(0.0, p["lift"] / 0.35)), k["size"]
    a = math.radians(k["stand"] * (1 - 0.8 * fly) + p["lean"])
    along, up = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
    middle = np.array([0.0, k["leg"] * (1 - 0.7 * p["lie"]) + p["lift"] + r * (0.72 + 0.3 * abs(math.sin(a)))])
    at = lambda x, y: middle + r * (along * x + up * y)  # noqa: E731
    out = [("fur", _shade(fur, 0.2), _through([at(-0.7, 0.1), at(-1.0, 0.12), at(-1.0 - 2 * k["tail"], 0.3 + p["tail"] / 40), at(-1.0 - 2 * k["tail"], -0.02 + p["tail"] / 40), at(-0.95, -0.2)]))]

    def wing(color, dx: float, late: float) -> None:
        lift = p["wing"] - late
        root = at(0.15 + dx, 0.35)
        v = math.radians(205 - lift * (0.6 + 0.4 * (dx == 0))) + a * 0.5
        out_, side = np.array([math.cos(v), math.sin(v)]), np.array([-math.sin(v), math.cos(v)])
        w = r * (1.15 + 0.55 * min(1, abs(lift) / 60))
        out.append(("wing", color, _through([root + side * 0.12, root + out_ * w * 0.5 + side * 0.16, root + out_ * w, root + out_ * w * 0.8 - side * 0.17, root + out_ * w * 0.4 - side * 0.26, root - side * 0.2])))

    def leg(s: str, x: float) -> None:
        start = at(x, -0.55)
        tuck = 55 * fly
        knee = start + 0.55 * k["leg"] * _way(p[f"{s}0"] - tuck)
        end = knee + 0.65 * k["leg"] * _way(p[f"{s}1"] - tuck * 1.4)
        if not fly:
            end[1] = max(end[1], 0.035)
        out.append(("beak", beak, _hose(_bend(start, knee, end), [0.035] * 7)))
        out.append(("beak", beak, _hose([end + [-0.06, 0], end + [0.05, 0.0], end + [0.15, -0.01]], [0.03, 0.04, 0.025])))

    if p["wing"] > 20:
        wing(_shade(fur, 0.25), 0.2, 12)
    else:
        wing(_shade(fur, 0.25), 0.1, 0)
    leg("rl", 0.1)
    leg("ll", -0.1)
    out.append(("fur", fur, _through([at(math.cos(v) * (1.05 if math.cos(v) < 0 else 0.95), 0.78 * math.sin(v)) for v in np.linspace(0, 2 * np.pi, 12, endpoint=False)])))
    out.append(("belly", belly, _through([at(0.88, 0.05), at(0.62, -0.5), at(0.1, -0.74), at(-0.45, -0.62), at(-0.1, -0.3), at(0.4, -0.02)])))
    start = at(0.72, 0.42)
    head = _Head(start + np.array([0.12, k["neck"] + 0.2 * (1 - 0.6 * fly) + 0.004 * p["neck"]]), p["tilt"] - p["neck"] * 0.5, k["head"] / 0.3)
    out.append(("fur", ManimColor(k["face"] or fur), _hose([at(0.5, 0.2), start, head.m], [r * 0.5, r * 0.48, k["head"] * 0.85])))
    if k["crest"]:
        out += [("crest", ManimColor(k["crest"]), head.oval(x, y, 0.075)) for x, y in ((-0.08, 0.3), (0.03, 0.34), (0.14, 0.3))]
    gap = 0.12 * p["open"]
    out.append(("beak", _shade(beak, 0.2), head.shape([(0.2, -0.04), (0.28 + k["bill"], -0.05 - gap), (0.18, -0.15)])))
    out.append(("fur", ManimColor(k["face"] or fur), head.oval(0, 0, 0.3)))
    out.append(("beak", beak, head.shape([(0.2, 0.09), (0.31 + k["bill"], -0.02 + gap * 0.3), (0.2, -0.07)])))
    if k["crest"]:
        out.append(("crest", ManimColor(k["crest"]), head.oval(0.24, -0.2, 0.05, 0.085)))
    out += _eye(head, 0.09, 0.06, p, 0.72, 1)
    wing(_shade(fur, 0.1), 0.0, 0.0)
    return out


_MAKES = {"person": _person, "beast": _beast, "bird": _bird}


# -- who belongs to a word -----------------------------------------------------------------

_ALSO = {word: name for words, name in (
    ("human friend customer someone somebody player neighbour neighbor guy adult patient passenger driver artist citizen visitor", "person"), ("father dad husband gentleman uncle", "man"), ("mother mum mom wife lady aunt", "woman"), ("child kid son", "boy"), ("daughter", "girl"), ("toddler infant", "baby"),
    ("grandfather granddad", "grandpa"), ("grandmother granny", "grandma"), ("health-worker surgeon", "doctor"), ("chemist professor researcher inventor", "scientist"), ("pupil", "student"), ("chef baker", "cook"), ("builder construction-worker engineer mechanic", "worker"), ("policeman policewoman police-officer cop", "police"),
    ("fireman", "firefighter"), ("prince", "king"), ("princess", "queen"), ("burglar robber", "thief"), ("mage magician merlin", "wizard"), ("cavewoman neanderthal", "caveman"), ("runner sprinter", "athlete"), ("boss office-worker manager banker seller salesman", "businessman"),
    ("puppy hound guide-dog", "dog"), ("kitten kitty black-cat", "cat"), ("pony stallion mare", "horse"), ("bull ox calf", "cow"), ("piglet hog", "pig"), ("ewe lamb ram", "sheep"), ("lioness", "lion"), ("polar-bear grizzly", "bear"), ("rat", "mouse"), ("bunny hare", "rabbit"), ("doe stag reindeer", "deer"), ("two-hump-camel", "camel"),
    ("robin sparrow songbird bluebird", "bird"), ("duckling mallard", "duck"), ("hen", "chicken"), ("cockerel", "rooster"), ("hawk falcon", "eagle"), ("pigeon", "dove"), ("raven blackbird", "crow"), ("chick front-facing-baby-chick", "baby-chick"),
) for word in words.split()}
_NOBODY = re.compile(r"\b(hot dogs?|teddy|toy|rubber duck|guinea|computer mouse|koala|panda|dead|baby [a-z]+|cells?)\b")
_OWN_COLOUR = {"polar-bear": "#F4F6FA", "black-cat": "#33303B", "rat": "#6F6A75"}


def who(words) -> tuple[str, str] | None:
    """The kind of character and its name for some words, such as "a brown dog", or None. In "dog food" nobody walks."""
    said = re.split(r"\b(?:with|in|on|of|at|who|that|and|from|holding|wearing|walking|running|standing|sitting)\b", str(words).lower().replace("_", " "))[0]
    said = re.sub(r"[^a-z\- ]", "", said).split()
    if not said:
        return None
    if _NOBODY.search(" ".join(said)):
        return None
    for last in ("-".join(said[-2:]), said[-1]):
        for form in (last, last.removesuffix("s")):
            name = _ALSO.get(form, form)
            if name == "man" and "old" in said:
                name = "grandpa"
            if name == "woman" and "old" in said:
                name = "grandma"
            for kind, names in (("person", _WHO), ("beast", _BEASTS), ("bird", _BIRDS)):
                if name in names:
                    return kind, name
    return None


# -- movements -----------------------------------------------------------------------------

def _pulse(u: float, a: float, b: float) -> float:
    """0 before a, 1 at b and after it."""
    return smooth(min(1.0, max(0.0, (u - a) / (b - a))))


def _leap(u: float) -> tuple[float, float]:
    """How deep somebody bends the knees, and how high they are, during a jump."""
    air = min(1.0, max(0.0, (u - 0.25) / 0.5))
    return max(0.0, 1 - abs(u - 0.13) / 0.13, 1 - abs(u - 0.86) / 0.12), 4 * air * (1 - air)


def _person_does(what: str, u: float, t: float) -> dict:
    s = math.sin
    if what == "waves":
        return {"ra0": 118, "ra1": 165 + 26 * s(11 * t), "smile": 1, "open": 0.5, "tilt": 5}
    if what == "cheers":
        return {"la0": -142, "la1": -165 + 12 * s(12 * t), "ra0": 142, "ra1": 165 + 12 * s(12 * t), "lift": 0.24 * abs(s(7 * t)), "smile": 1, "open": 0.9, "up": 0.8}
    if what == "points":
        return {"ra0": 82, "ra1": 90, "turn": 0.6, "lookx": 1, "up": 0.4}
    if what == "thinks":
        return {"ra0": 34, "ra1": 205, "la0": -12, "la1": 62, "lookx": 0.7, "looky": 0.9, "tilt": 7, "up": 0.6, "smile": 0.0, "turn": 0.25}
    if what == "shrugs":
        return {"la0": -42, "la1": -112, "ra0": 42, "ra1": 112, "up": 1.0, "tilt": 9, "smile": -0.2}
    if what == "dances":
        w = s(6.5 * t)
        return {"la0": -90 - 60 * w, "la1": -130 - 60 * w, "ra0": 90 - 60 * w, "ra1": 130 - 60 * w, "lean": 9 * w, "tilt": -10 * w, "turn": 0.35 * w, "ll0": -14 + 16 * w, "ll1": 4 - 24 * max(0, w), "rl0": 14 + 16 * w, "rl1": -4 - 24 * min(0, w), "lift": 0.08 * abs(math.cos(6.5 * t)), "smile": 1, "open": 0.6}
    if what == "throws":
        back, go = _pulse(u, 0, 0.4), _pulse(u, 0.42, 0.62)
        return {"ra0": 16 - 130 * back + 200 * go, "ra1": 6 - 175 * back + 260 * go, "la0": 40 * back - 60 * go, "la1": 70 * back - 90 * go, "lean": -10 * back + 24 * go, "turn": 0.8, "lookx": 0.8}
    if what == "hits":
        back, go = _pulse(u, 0, 0.35), _pulse(u, 0.37, 0.5)
        return {"ra0": -30 * back + 118 * go, "ra1": 100 * back - 12 * go, "la0": 30, "la1": 120, "lean": -8 * back + 24 * go, "turn": 0.9, "rl0": 20 * go, "ll0": -22 * go, "ll1": -26 * go}
    if what == "kicks":
        back, go = _pulse(u, 0, 0.35), _pulse(u, 0.37, 0.52)
        return {"rl0": -34 * back + 114 * go, "rl1": -80 * back + 162 * go, "lean": 6 * back - 20 * go, "la0": 40 * go, "la1": 60 * go, "ra0": -50 * go, "ra1": -30 * go, "turn": 0.8}
    if what == "eats":
        w = 0.5 + 0.5 * s(9 * t)
        return {"ra0": 38, "ra1": 176 + 24 * w, "open": 0.9 * w, "smile": 0.7, "turn": 0.2}
    if what == "hugs":
        return {"la0": 62, "la1": 98, "ra0": 74, "ra1": 104, "turn": 0.8, "lid": 0.05, "smile": 1, "lean": 6}
    if what == "carries":
        return {"la0": 28, "la1": 96, "ra0": 40, "ra1": 98, "turn": 0.75, "lean": -5}
    if what == "laughs":
        return {"lean": -7 + 3 * s(16 * t), "tilt": -8, "open": 1.0, "smile": 1, "lid": 0.08, "lift": 0.03 * abs(s(16 * t)), "la0": -20, "la1": 82, "ra0": 20, "ra1": -82}
    if what == "cries":
        return {"ra0": 40, "ra1": 197, "la0": -40, "la1": -197, "lean": 5, "tilt": 6 + 3 * s(10 * t), "smile": -1, "open": 0.5, "lid": 0.05, "brow": -1}
    if what == "shakes":
        return {"lean": 2.6 * s(46 * t), "la0": -14, "la1": 140, "ra0": 14, "ra1": -140, "rl0": -3, "ll0": 3, "rl1": 9, "ll1": -9}
    if what == "sleeps":
        return {"lid": 0.0, "tilt": 15 + 2 * s(2 * t), "lean": 4 + 1.5 * s(2 * t), "open": 0.16 + 0.12 * s(2 * t), "smile": 0.2}
    if what == "faints":
        return {"lid": 0.0, "la0": -120, "la1": -150, "ra0": 120, "ra1": 150, "open": 0.4, "smile": 0, "tilt": 8}
    if what == "jumps":
        low, high = _leap(u)
        return {"lift": 0.95 * high, "ll0": -40 * low - 12 * high, "ll1": 42 * low - 30 * high, "rl0": 40 * low + 12 * high, "rl1": -42 * low + 6 * high, "la0": -16 + 40 * low - 125 * high, "la1": -6 + 30 * low - 150 * high, "ra0": 16 - 40 * low + 125 * high, "ra1": 6 - 30 * low + 150 * high, "open": 0.7 * high, "smile": 1}
    if what == "looks":
        return {"turn": 0.8 * s(2 * math.pi * u), "lookx": s(2 * math.pi * u), "up": 0.5}
    if what == "refuses":
        return {"turn": 0.5 * s(12 * t), "lookx": 0.4 * s(12 * t), "smile": -0.5, "brow": 0.4}
    if what == "nods":
        return {"looky": -0.7 * abs(s(7 * t)), "tilt": 0, "lean": 3 * abs(s(7 * t)), "smile": 0.8}
    if what == "works":
        w = s(9 * t)
        return {"ra0": 80 + 30 * w, "ra1": 120 + 50 * w, "la0": 24, "la1": 70, "lean": 8 - 4 * w, "turn": 0.8, "looky": -0.5}
    if what == "sits":
        return {"ll0": 82, "ll1": 4, "rl0": 86, "rl1": 8, "turn": 0.8, "la0": 20, "la1": 70, "ra0": 24, "ra1": 74}
    return {}


def _beast_does(what: str, u: float, t: float) -> dict:
    s = math.sin
    if what in ("eats", "drinks"):
        return {"neck": -78, "open": 0.4 + 0.4 * s(11 * t), "tail": 8 * s(4 * t)}
    if what == "faints":  # it lies on its back, and its legs are in the air
        return {"lid": 0.0, "open": 0.5, "neck": -20, "tail": 30, "la0": 12, "ll0": -10, "ra1": 16, "rl1": -14}
    if what == "sleeps":
        return {"lie": 1.0, "neck": -42 + 2 * s(2 * t), "lid": 0.0, "tail": -10}
    if what == "sits":
        return {"lie": 1.0, "tail": 14 * s(6 * t)}
    if what == "jumps":
        low, high = _leap(u)
        return {"lie": 0.35 * low, "lift": 0.75 * high, "la0": 50 * high, "ra0": 60 * high, "ll0": -55 * high, "rl0": -48 * high, "lean": 14 * math.cos(math.pi * min(1, max(0, (u - 0.25) * 2))) * min(1, 4 * high), "tail": 20 * high, "smile": 1}
    if what in ("cheers", "dances", "hugs", "laughs", "waves"):
        return {"lift": 0.16 * abs(s(8 * t)), "lean": 5 * s(8 * t), "tail": 30 * s(16 * t), "neck": 8, "smile": 1, "open": 0.7, "tilt": 5 * s(8 * t)}
    if what in ("shakes", "refuses"):
        return {"lean": 1.8 * s(46 * t), "neck": -8, "tail": -25}
    if what in ("hits", "kicks", "throws", "points", "works", "carries"):
        go = math.sin(math.pi * u)
        return {"neck": -26 * go, "lean": -9 * go, "la0": 30 * go, "ra0": 12 * go}
    if what == "looks":
        return {"neck": 14, "tilt": 12 * s(3 * t), "lookx": s(3 * t)}
    if what == "nods":
        return {"neck": -14 * abs(s(7 * t))}
    if what == "thinks":
        return {"tilt": 14, "looky": 0.9, "up": 0.8}
    if what == "cries":
        return {"neck": -18, "lid": 0.1, "smile": -1, "open": 0.4}
    return {}


def _bird_does(what: str, u: float, t: float) -> dict:
    s = math.sin
    if what in ("eats", "drinks"):
        w = 0.5 + 0.5 * s(9 * t)
        return {"lean": -40 - 24 * w, "neck": 30 * w, "tail": 6 * w}
    if what in ("cheers", "dances", "waves", "hugs", "laughs"):
        return {"wing": 60 + 50 * s(14 * t), "lift": 0.14 * abs(s(7 * t)), "open": 0.6, "tilt": 10 * s(7 * t)}
    if what in ("sleeps", "faints", "sits"):
        return {"lie": 1.0, "lid": 0.0 if what != "sits" else 1.0, "tilt": 12, "lean": 2 * s(2 * t)}
    if what == "jumps":
        return {"lift": 0.7 * _leap(u)[1], "wing": 80 * _leap(u)[1]}
    if what in ("shakes", "refuses"):
        return {"lean": 3 * s(46 * t), "wing": 12}
    return _beast_does(what, u, t) | {"lie": 0.0}


_CAN = {"person": _person_does, "beast": _beast_does, "bird": _bird_does}
DOES = ("waves", "cheers", "points", "thinks", "shrugs", "dances", "throws", "hits", "kicks", "eats", "drinks", "hugs", "carries", "laughs", "cries", "shakes", "sleeps", "faints", "jumps", "looks", "refuses", "nods", "works", "sits", "talks")
STAYS = ("sleeps", "faints", "sits", "carries", "points", "thinks")  # until they do something else


def _steps(kind: str, phase: float, fast: float, way: float) -> dict:
    """The legs and arms of somebody on the way. ``fast`` goes from 0, walking, to 1, running."""
    s, c = math.sin, math.cos
    if kind == "person":
        def leg(x: float) -> tuple[float, float]:
            thigh = (25 * s(x)) * (1 - fast) + (14 + 42 * s(x)) * fast
            return way * thigh, way * (thigh - 36 * max(0.0, c(x)) * (1 - fast) - (16 + 66 * max(0.0, c(x))) * fast)

        def arm(x: float) -> tuple[float, float]:
            swing = (24 * (1 - fast) + 48 * fast) * s(x)
            return way * swing, way * (swing + 14 + 72 * fast)

        (ll0, ll1), (rl0, rl1), (la0, la1), (ra0, ra1) = leg(phase), leg(phase + math.pi), arm(phase + math.pi), arm(phase)
        return {"ll0": ll0, "ll1": ll1, "rl0": rl0, "rl1": rl1, "la0": la0, "la1": la1, "ra0": ra0, "ra1": ra1, "lean": way * (2 + 9 * fast), "lift": 0.09 * fast * abs(c(phase)), "turn": 0.95 * way}
    if kind == "bird":
        return {"ll0": 26 * s(phase), "ll1": -20 * s(phase), "rl0": -26 * s(phase), "rl1": 20 * s(phase), "neck": 10 * s(2 * phase), "lean": -4}

    def leg4(x: float) -> tuple[float, float]:
        thigh = (24 + 18 * fast) * s(x)
        return thigh, thigh - (34 + 30 * fast) * max(0.0, c(x))

    ahead = 0.9 * fast  # when it gallops, the two front legs go almost together
    out = {}
    for name, x in (("la", phase), ("rl", phase + ahead * 0.35), ("ra", phase + math.pi * (1 - fast) + ahead * 0.5), ("ll", phase + math.pi)):
        first, second = leg4(x if name != "rl" else x + math.pi * fast)
        out[f"{name}0"], out[f"{name}1"] = REST[f"{name}0"] + first, REST[f"{name}1"] + second
    return out | {"lean": 6 * fast * c(phase), "lift": 0.1 * fast * max(0.0, s(phase + 0.6)), "neck": (3 + 5 * fast) * s(phase), "tail": 12 * s(phase) - 20 * fast}


# -- a character ---------------------------------------------------------------------------

_FLIERS = ("bird", "eagle", "dove", "crow", "parrot", "owl")


class Character(VGroup):
    """Somebody who can move. ``live`` is called for every picture of the video: legs walk when it is carried along, eyes blink, and gestures play."""

    def __init__(self, words="person", height: float = 2.4, name: str = "", feels: str = "calm"):
        from clawkit_words import colour_in

        from .stage import _colour

        self.kind, self.who = who(words) or ("person", "person")
        self.seed = sum(ord(c) * (i + 3) for i, c in enumerate(f"{words}{name}".lower()))
        color = _colour(colour_in(str(words)))
        own = next((c for w, c in _OWN_COLOUR.items() if w in str(words).lower().replace(" ", "-")), None)
        if self.kind == "person":
            look = {**_PERSON, **_WHO[self.who]}
            look["skin"] = look["skin"] or _SKIN[self.seed % 5]
            look["hair"] = look["hair"] or _HAIR[(self.seed // 5) % 5]
            if self.who == "person":
                look |= {"style": ("short", "long", "bun", "wild")[self.seed % 4], "top": ("#2F80ED", "#E6397C", "#27AE60", "#F2994A", "#8E6BD8", "#EB5757")[self.seed % 6]}
            if color is not None:
                look["coat" if look["coat"] else "top"] = color.to_hex()
        else:
            look = {**_BEAST, **_BEASTS[self.who]} if self.kind == "beast" else {**_BIRD, **_BIRDS[self.who]}
            if color is not None or own:
                look["fur"] = own or color.to_hex()
                if self.kind == "bird":
                    look["belly"] = _light(look["fur"], 0.5).to_hex()
        if not theme.is_light():  # dark shoes and dark hair have to be seen in front of the night
            for k in ("hair", "low", "shoe", "fur"):
                if (shade := look.get(k)) and shade != "skin" and sum(ManimColor(shade).to_rgb()) < 0.75:
                    look[k] = _light(shade, 0.16).to_hex()
        self.look = look
        self.rest = {**REST, "turn": 0.0 if self.kind == "person" else 1.0}
        if self.kind != "person":
            self.rest["smile"] = 0.6
        self.pose = dict(self.rest)
        self.frame = VMobject(stroke_width=0, fill_opacity=0)
        self.frame.set_points(np.array([[0.25, 0, 0]] * 4 + [[0, 0, 0]] * 4 + [[0, 0.25, 0]] * 4, dtype=float))
        self.parts, self.clothes = [], []
        for what, colour, points in self._draw():
            part = VMobject(stroke_width=0, fill_color=colour, fill_opacity=1)
            part.set_points(points)
            self.parts.append(part)
            if what == "top":
                self.clothes.append(part)
        super().__init__(self.frame, *self.parts)
        self.time, self.phase, self.gait, self.fast, self.toward, self.aloft = 0.0, 0.0, 0.0, 0.0, 0.0, False
        self.moods, self.gesture, self.before, self.talks_until, self.spot = {}, None, {}, -1.0, None
        self.busy, self.rising = False, False  # somebody else moves it now, it is getting up
        self.down, self.tilted, self.still = False, None, 0.0  # lies there on purpose, the angle a moment ago, how long nobody has turned it
        self.can_fly = self.kind == "bird" and self.who in _FLIERS
        self.feels = feels
        self.claw_icon = self.who  # the layout check treats it as one thing
        self.picture = self
        self.feel(feels, at_once=True)
        self.take({**self.rest, **self.moods})
        self.scale(height / max(self.height, 1e-6)).move_to([0, 0, 0])

    def _draw(self) -> list:
        return _MAKES[self.kind](self.look, self.pose)

    @property
    def size(self) -> float:
        """How large one unit of the drawing is on the screen."""
        return 4 * float(np.linalg.norm(self.frame.points[8] - self.frame.points[4]))

    @property
    def head(self) -> np.ndarray:
        """The place just above the head."""
        return self.get_top()

    def take(self, pose: dict) -> Character:
        """Stand in a pose, wherever the frame is now and however it is turned or squashed."""
        self.pose = {**self.rest, **pose}
        f = self.frame.points
        middle, across, up = f[4], 4 * (f[0] - f[4]), 4 * (f[8] - f[4])
        if self.kind != "person":  # an animal is drawn from the side, so it turns around like a sheet of paper
            across = across * (self.pose["turn"] if abs(self.pose["turn"]) > 0.08 else 0.08)
        for part, (_, _, points) in zip(self.parts, self._draw()):
            part.points = middle + points[:, :1] * across + points[:, 1:2] * up
        return self

    def at_rest(self) -> Character:
        """Its usual size, without raised arms, so it can be measured and placed."""
        return self.take({**self.rest, **self.moods})

    # -- what it does ------------------------------------------------------------------

    def feel(self, feels: str, at_once: bool = False) -> Character:
        self.feels = feels if feels in FEELS else "calm"
        if at_once:
            self.moods = {k: FEELS[self.feels].get(k, self.rest[k]) for k in ("smile", "open", "brow", "up", "lid", "wide", "looky", "tilt")}
        return self

    def do(self, what: str, seconds: float = 1.5) -> Character:
        """Start a gesture. It flows out of whatever it does now, and back at the end."""
        self.before = dict(self.pose)
        self.down = what == "faints" or self.down and what == "talks"
        if what == "talks":
            self.talks_until = self.time + seconds
        else:
            self.gesture = (what, self.time, max(seconds, 0.2)) if what in DOES else None
        return self

    def face_to(self, way: float) -> Character:
        """Look to the left (-1), to the right (1) or at us (0)."""
        self.toward = float(np.clip(way, -1, 1))
        return self

    def live(self, dt: float) -> None:
        """One moment later."""
        if len(self.submobjects) != len(self.parts) + 1 or not np.isfinite(self.frame.points).all():
            return  # it is turning into something else
        self.time += dt
        self._stand_up(dt)
        t, size = self.time, self.size
        soon = lambda rate: 1 - math.exp(-rate * dt)  # noqa: E731
        here = self.frame.points[4].copy()
        speed = np.zeros(2)
        if self.spot is not None and dt > 1e-6 and size > 1e-3 and abs(size / max(self.spot[1], 1e-6) - 1) < 0.04:
            forward = self.frame.points[0] - self.frame.points[4]
            speed = np.array([np.dot(here - self.spot[0], forward / max(np.linalg.norm(forward), 1e-9)), (here - self.spot[0])[1]]) / dt / size  # in its own units, so a mouse makes more steps than an elephant
        self.spot = (here, size)
        across = float(speed[0])
        walks = min(1.0, abs(across) / 0.45) if 0.3 < abs(across) < 40 else 0.0  # a small nudge is no walk
        self.gait += (walks - self.gait) * soon(14)
        flies = self.aloft or (self.kind == "bird" and self.who in _FLIERS and (abs(across) > 1.2 or abs(speed[1]) > 0.8))
        self.fast += (_pulse(abs(across), 1.5, 3.2) * (walks > 0) - self.fast) * soon(9)
        stride = (1.55 + 1.6 * self.fast) * max(self.look["leg"], 0.3) if self.kind != "bird" else 0.5
        self.phase += min(2 * math.pi * abs(across) * dt / stride, 1.1 + 16 * dt)
        way = float(np.sign(across)) if walks else 0.0
        # its mood, its breath and its eyes
        for k, now in self.moods.items():
            self.moods[k] = now + (FEELS[self.feels].get(k, self.rest[k]) - now) * soon(11)
        pose = {**self.rest, **self.moods}
        breath = math.sin(2.1 * t + self.seed)
        pose["lean"] += 0.7 * breath
        for k, much in (("la0", -2.2), ("la1", -2.6), ("ra0", 2.2), ("ra1", 2.6)):
            pose[k] += much * breath if self.kind == "person" else 0
        pose["tail"] += (22 * math.sin(9 * t) if self.who == "dog" and self.feels in ("happy", "proud", "in love") else 7 * math.sin(1.9 * t + self.seed))
        pose["neck"] += 1.6 * breath
        blink = (t + self.seed * 0.37) % 3.4
        if blink < 0.16 and pose["lid"] > 0.1:
            pose["lid"] *= abs(blink - 0.08) / 0.08
        # what it does with its arms
        if self.gesture:
            what, since, seconds = self.gesture
            u = (t - since) / seconds
            stays = what in STAYS
            if u >= 1 and not stays:
                self.gesture = None
            else:
                goal = _CAN[self.kind](what, min(u, 1.0), t - since)
                goal = self._mirrored(goal) if self.kind == "person" and (way or self.toward) < 0 else goal
                much = smooth(min(1.0, (t - since) / 0.22)) * (1 if stays else smooth(min(1.0, max(0.0, (since + seconds - t) / 0.22))))
                for k, g in goal.items():
                    if k == "turn" and self.kind != "person":
                        continue
                    pose[k] += (g - pose[k]) * much
        if t < self.talks_until:
            pose["open"] = 0.15 + 0.5 * abs(math.sin(8.3 * t) * math.sin(3.1 * t + 1))
            pose["smile"] = max(pose["smile"], 0.3) if self.feels in ("calm", "happy", "proud", "in love") else pose["smile"]
            pose["tilt"] += 3 * math.sin(3.4 * t)
            if self.kind == "person" and not self.gesture and self.gait < 0.3:
                side = "la" if self.toward < 0 else "ra"
                sign, w = (-1 if side == "la" else 1), 0.5 + 0.5 * math.sin(3.4 * t)
                pose[f"{side}0"], pose[f"{side}1"] = sign * (24 + 14 * w), sign * (92 + 34 * w)
        # where it goes
        if self.gait > 0.02 and not flies:
            for k, g in _steps(self.kind, self.phase, self.fast, way or (1.0 if self.pose["turn"] >= 0 else -1.0)).items():
                if k == "turn" or (self.gesture and k in ("la0", "la1", "ra0", "ra1") and self.kind == "person"):
                    continue
                pose[k] += (g - pose[k]) * self.gait
        if flies:
            pose |= {"lift": 0.4, "wing": 25 + 62 * math.sin((13 if walks else 9) * t), "lie": 0.0}
        aim = 0.95 * way if walks else self.toward * (0.7 if self.kind == "person" else 1) if self.toward or self.kind == "person" else math.copysign(1, self.pose["turn"])
        if self.gesture and self.kind == "person" and not walks and "turn" in (g := _CAN["person"](self.gesture[0], min(1.0, (t - self.gesture[1]) / self.gesture[2]), t - self.gesture[1])):
            aim = -g["turn"] if self.toward < 0 else g["turn"]
        pose["turn"] = self.pose["turn"] + (aim - self.pose["turn"]) * soon(13)
        if self.kind == "person" and not self.gesture:
            pose["lookx"] = 0.7 * (way or self.toward)
        self.take(pose)

    def _stand_up(self, dt: float) -> None:
        """Whoever was turned upside down and left like that gets back on their feet."""
        up, across = self.frame.points[8] - self.frame.points[4], self.frame.points[0] - self.frame.points[4]
        angle = math.atan2(-up[0], up[1])
        turned = self.tilted is None or abs(angle - self.tilted) > 1e-3
        self.still = 0.0 if turned else self.still + dt
        if self.busy:
            self.still = 0.0
        elif not self.down and abs(angle) > 0.7 and (self.still > 0.35 or self.rising):
            if not self.rising:
                self.rising, self.floor = True, self.get_bottom()[1]
            step = math.copysign(min(abs(angle), 7.5 * dt), -angle)
            self.rotate(step, about_point=self.get_center())
            self.shift([0, self.floor - self.get_bottom()[1], 0])
            angle += step
        elif self.rising:
            self.rotate(-angle, about_point=self.get_center())
            self.shift([0, self.floor - self.frame.points[4][1], 0])  # the feet are where the lowest part was
            self.rising, angle = False, 0.0
        self.tilted = angle

    @staticmethod
    def _mirrored(pose: dict) -> dict:
        swap = {"la0": "ra0", "la1": "ra1", "ra0": "la0", "ra1": "la1", "ll0": "rl0", "ll1": "rl1", "rl0": "ll0", "rl1": "ll1"}
        return {swap.get(k, k): -v if k in swap or k in ("lean", "tilt", "turn", "lookx") else v for k, v in pose.items()}


def cast_in(mobs) -> list[Character]:
    return [m for mob in mobs for m in mob.get_family() if isinstance(m, Character)]


class Does(Animation):
    """Somebody does something where they stand, for as long as this lasts."""

    def __init__(self, thing, what: str, run_time: float = 1.6, **kwargs):
        self.what = what
        super().__init__(thing, run_time=run_time, rate_func=linear, **kwargs)

    def begin(self) -> None:
        super().begin()
        for c in cast_in([self.mobject]):
            if self.what in FEELS:
                c.feel(self.what)
            c.do(self.what, self.run_time)

    def interpolate_mobject(self, alpha: float) -> None:
        pass


@forgiving
def character(words="person", height: float = 2.6, feels: str = "calm") -> Character:
    """Somebody who can move, such as "girl", "old man", "red bird" or "horse"."""
    return Character(words, float(height), feels=feels)


@forgiving
def act(thing, what: str = "waves", run_time: float = 1.6) -> Animation:
    """Animation: somebody waves, jumps, dances, thinks and so on. A thing without arms hops or trembles instead."""
    from .free import hop, shake

    what = _doing(str(what))
    if cast_in([thing]):
        return Does(thing, what, run_time)
    return shake(thing, run_time) if what in ("shakes", "refuses", "cries", "hits") else hop(thing, 2, run_time)


_SEEN = re.compile(r"\b(wav|cheer|think|wonder|shrug|danc|throw|kick|punch|eat|chew|drink|hug|carr|laugh|cr(?:y|ies)|trembl|shiver|sneez|cough|sleep|yawn|faint|jump|nod|sit|talk|speak|shout|point)(?:s|es|ing|ies)?\b")


def doing_in(sentence: str, words: str) -> str | None:
    """What somebody does in a sentence such as "The cat sleeps on the sofa", or None."""
    said = sentence.lower()
    for name in sorted({w for w in re.findall(r"[a-z]+", words.lower()) if len(w) > 2 and who(w)}, key=len, reverse=True):
        for found in re.finditer(rf"\b{name}s?\b", said):
            after = re.split(r"[.;:!?]", said[found.end():])[0]
            verb = _SEEN.search(" ".join(after.split()[:4]))
            if verb and not re.search(r"\b(not|never|cannot|can't|don't|doesn't|no|to be)\b", after[:verb.start() + 12]):
                return {"cr": "cries", "carr": "carries", "chew": "eats", "cough": "shakes", "shout": "talks"}.get(verb[1][:4] if verb[1] in ("carr", "chew") else "cr" if verb[1].startswith("cr") else verb[1], _doing(verb[1]))
    return None


def _doing(what: str) -> str:
    """The nearest thing they can do: "wave", "waving" and "waves" are the same."""
    what = what.lower().strip()
    if what in DOES or what in FEELS:
        return what
    stem = re.sub(r"(ing|es|s|e|ed)$", "", what)
    alike = {"celebrat": "cheers", "clap": "cheers", "sneez": "shakes", "trembl": "shakes", "shiver": "shakes", "yawn": "sleeps", "punch": "hits", "speak": "talks", "say": "talks", "walk": "looks", "run": "jumps", "lift": "carries", "hold": "carries", "push": "hits", "smil": "happy", "wonder": "thinks", "ask": "shrugs", "hop": "jumps", "fall": "faints", "kiss": "hugs"}
    return next((d for d in DOES if d.startswith(stem) and len(stem) > 1), None) or next((goal for word, goal in alike.items() if stem.startswith(word)), "nods")
