"""Colour drawings of everyday things: Microsoft's Fluent Emoji (MIT licence), as normal Manim shapes.

The model asks for a word, such as icon("car"). Everyday words are translated to the names of the
collection. A word without a drawing becomes a box with that word, so a scene never fails over a picture.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from functools import cache
from pathlib import Path

import numpy as np
from manim import DOWN, CubicBezier, MoveAlongPath, SVGMobject, VGroup, config, interpolate_color

from . import theme
from .layout import regions, wrapped_text
from .tidy import forgiving

FILE = Path(os.environ.get("CLAW_RUNTIME") or Path(__file__).resolve().parents[2] / ".runtime") / "assets/fluent-emoji-flat/package/icons.json"
_TONE = re.compile(r"-(light|medium-light|medium|medium-dark|dark)(-|$)")
# Everyday word to the name in the collection.
_SAME = {word: name for words, name in (
    ("car auto cars vehicle traffic", "automobile"), ("moon", "full-moon"), ("earth globe world", "globe-showing-europe-africa"), ("planet saturn", "ringed-planet"),
    ("rain raining precipitation shower", "cloud-with-rain"), ("snow snowing ice-crystal frost", "snowflake"), ("water liquid drop raindrop vapor vapour steam", "droplet"),
    ("sea ocean waves river lake flood tsunami", "water-wave"), ("tree trees wood", "deciduous-tree"), ("forest pine", "evergreen-tree"),
    ("plant plants sprout seed seeds grow growth", "seedling"), ("leaf leaves", "leaf-fluttering-in-wind"), ("flower flowers", "blossom"), ("fruit apple", "red-apple"),
    ("milk", "glass-of-milk"), ("cheese", "cheese-wedge"), ("meat beef steak", "cut-of-meat"), ("insect caterpillar larva worm", "bug"), ("bee bees", "honeybee"),
    ("home", "house"), ("shop store market", "convenience-store"), ("office company business", "office-building"), ("city town", "cityscape"), ("road street way highway", "motorway"),
    ("plane flight aeroplane aircraft jet", "airplane"), ("bike cycle", "bicycle"), ("truck lorry delivery", "delivery-truck"), ("boat", "sailboat"),
    ("phone smartphone mobile cellphone", "mobile-phone"), ("computer pc screen monitor desktop", "desktop-computer"), ("tv", "television"),
    ("bulb lamp idea light-bulb lightbulb invention", "light-bulb"), ("plug electricity power socket", "electric-plug"), ("lightning energy voltage current", "high-voltage"),
    ("storm thunder thunderstorm", "cloud-with-lightning-and-rain"), ("wind air breeze", "wind-face"), ("heat hot temperature", "thermometer"), ("cold", "cold-face"),
    ("money dollar dollars cash salary", "money-bag"), ("card credit", "credit-card"), ("wallet purse", "purse"), ("cart trolley buy shopping", "shopping-cart"),
    ("gift present", "wrapped-gift"), ("bag", "shopping-bags"), ("box parcel", "package"), ("book reading study", "open-book"), ("paper document file text", "page-facing-up"),
    ("letter mail post message", "envelope"), ("email", "e-mail"), ("clock time hour watch", "alarm-clock"), ("date day-planner schedule", "calendar"),
    ("lock security secure password", "locked"), ("sword fight", "dagger"), ("tool tools repair fix", "wrench"), ("germ virus bacteria bacterium germs microbes cell", "microbe"),
    ("vaccine vaccination injection", "syringe"), ("medicine drug tablet", "pill"), ("doctor nurse", "health-worker"), ("patient", "face-with-thermometer"),
    ("heart love", "red-heart"), ("lung", "lungs"), ("blood", "drop-of-blood"), ("hand", "raised-hand"), ("people users customers crowd team", "busts-in-silhouette"),
    ("user profile somebody customer", "bust-in-silhouette"), ("family parents", "house-with-garden"), ("friend friends agreement deal", "handshake"), ("worker builder", "construction-worker"),
    ("king queen", "crown"), ("ball football", "soccer-ball"), ("music song", "musical-notes"), ("game gaming", "video-game"), ("dice", "game-die"), ("medal", "sports-medal"),
    ("flag goal finish", "chequered-flag"), ("map", "world-map"), ("bath", "bathtub"), ("clean wash", "sponge"), ("trash rubbish bin garbage waste", "wastebasket"),
    ("recycle recycling", "recycling-symbol"), ("smoke pollution", "fog"), ("oil petrol", "oil-drum"), ("gas fuel petrol-station", "fuel-pump"), ("solar sunlight sunshine", "sun"),
    ("sound volume noise speaker", "speaker-high-volume"), ("night", "night-with-stars"), ("day morning", "sunrise"), ("sleep sleeping rest", "sleeping-face"), ("dream", "thought-balloon"),
    ("happy smile joy", "grinning-face-with-smiling-eyes"), ("sad", "crying-face"), ("angry", "angry-face"), ("question why", "red-question-mark"), ("stop", "stop-sign"),
    ("yes correct right ok done", "check-mark-button"), ("no wrong false", "cross-mark"), ("up increase", "chart-increasing"), ("down decrease", "chart-decreasing"),
    ("chart statistics data", "bar-chart"), ("bus", "bus"), ("train", "locomotive"), ("rocket space", "rocket"), ("sick ill illness", "face-with-medical-mask"), ("body muscle strong strength", "flexed-biceps"),
    ("shield protection protect defence", "shield"), ("teapot", "teapot"), ("tea cup coffee", "hot-beverage"), ("kettle boil boiling cooking", "cooking"),
    ("eat food meal lunch dinner", "fork-and-knife-with-plate"), ("internet web network online", "globe-with-meridians"), ("server database storage", "file-cabinet"), ("chat talk speech conversation", "speech-balloon"),
    ("search find", "magnifying-glass-tilted-left"), ("fire flame burn", "fire"), ("volcano lava", "volcano"), ("desert", "desert"), ("fish", "fish"), ("exercise sport gym", "person-lifting-weights"),
    ("run running", "person-running"), ("walk walking", "person-walking"), ("photo picture", "framed-picture"), ("video film movie", "movie-camera"), ("win winner prize", "trophy"), ("warning danger", "warning"),
) for word in words.split()}


@cache
def _all() -> dict[str, dict]:
    return json.loads(FILE.read_text("utf-8"))["icons"] if FILE.exists() else {}


@cache
def _names() -> dict[str, frozenset[str]]:
    return {name: frozenset(name.split("-")) for name in _all() if not _TONE.search(name)}


def find(word: str, exact: bool = False) -> str | None:
    """The name of the drawing for a word. ``exact`` only accepts words that clearly mean one thing."""
    word = re.sub(r"[^a-z0-9]+", "-", str(word).lower()).strip("-")
    names = _names()
    for form in (word, re.sub(r"s$", "", word), re.sub(r"es$", "", word), re.sub(r"ies$", "y", word)):
        if _SAME.get(form) in names:
            return _SAME[form]
        if form in names:
            return form
    if exact or not word:
        return None
    parts = set(word.split("-"))
    if inside := [name for name, tokens in names.items() if parts <= tokens]:  # "polar bear" or "tennis"
        return min(inside, key=lambda n: (len(n.split("-")), n))
    return next((found for part in word.split("-") if len(part) > 2 and (found := find(part, exact=True))), None) if "-" in word else None


def _draw(name: str, height: float) -> SVGMobject:
    body = _all()[name]["body"]
    file = config.get_dir("text_dir") / f"icon-{hashlib.sha1(body.encode()).hexdigest()[:16]}.svg"
    if not file.exists():
        file.parent.mkdir(parents=True, exist_ok=True)
        # The empty square keeps every drawing at the size the artist gave it.
        file.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 32 32">{body}</svg>', "utf-8")
    drawing = SVGMobject(str(file), height=height, stroke_width=0)
    parts = [m for m in drawing.family_members_with_points() if m.get_fill_opacity() > 0.05]
    sizes = [max(m.width * m.height, 1e-6) for m in parts]
    # How different the colours are, not only how bright: a yellow moon is easy to see on white paper.
    differs = [float(np.linalg.norm(m.get_fill_color().to_rgb() - theme.BACKGROUND.to_rgb())) for m in parts]
    if sum(size * d for size, d in zip(sizes, differs)) < 0.45 * sum(sizes):  # a dark drawing on a dark background, such as the musical notes
        for m in parts:
            m.set_fill(interpolate_color(m.get_fill_color(), theme.INK, 0.5), m.get_fill_opacity())
    drawing.claw_icon = name  # the layout check treats it as one thing
    return drawing


@forgiving
def icon(name, height: float = 1.8, label: str = "") -> VGroup:
    """A colour drawing of an everyday thing, with a word below it if you like."""
    from .parts import box

    found = find(name)
    if found is None:
        return box(label or name)
    drawing = _draw(found, height)
    group = VGroup(drawing)
    group.picture = drawing
    if label:
        words = wrapped_text(label, theme.SMALL, max(3.0, height * 1.4), color=theme.INK, font=theme.FONT).next_to(drawing, DOWN, buff=0.18)
        group.add(words)
        group.words = words
    return group


@cache
def _nature() -> frozenset[str]:
    file = FILE.with_name("metadata.json")
    return frozenset(json.loads(file.read_text("utf-8")).get("categories", {}).get("Animals & Nature", [])) if file.exists() else frozenset()


def is_animal_or_plant(word) -> bool:
    return find(word, exact=True) in _nature()


@forgiving
def fly(thing, direction=None, run_time: float = 2.5) -> MoveAlongPath:
    """Animation: something flies off in a light curve, such as a bird, a plane or a butterfly."""
    area, start = regions()["main"], thing.get_center()
    room = [area.left + thing.width / 2, area.right - thing.width / 2, area.bottom + thing.height / 2, area.top - thing.height / 2]
    end = start + (np.array([3.5, 1.5, 0]) if direction is None else np.array([*np.array(direction, dtype=float)[:2], 0]))
    end = np.array([np.clip(end[0], room[0], max(room[:2])), np.clip(end[1], room[2], max(room[2:])), 0])
    if np.linalg.norm(end - start) < 1.6:  # no room above, or only UP: fly to the side with more space
        side = room[1] - start[0] >= start[0] - room[0]
        end = np.array([min(start[0] + 4, room[1]) if side else max(start[0] - 4, room[0]), max(end[1], start[1]), 0])
    way = end - start
    curve = np.array([0, -min(0.8, 0.2 * np.linalg.norm(way), max(0, start[1] - room[2])), 0])  # a dip first, so it stays below the title
    path = CubicBezier(start, start + way * 0.33 + curve, start + way * 0.66 + curve, end)
    return MoveAlongPath(thing, path, run_time=run_time)


def for_all(words) -> list[str | None]:
    """A drawing for each word, but only if every word has an obvious one. A mix would look unfinished."""
    found = [find(w, exact=True) if isinstance(w, str) else None for w in words]
    return found if all(found) else [None] * len(found)
