"""Measure what is on screen while a scene runs, and describe layout problems.

Works on any Manim scene. Positions are read from the objects themselves, so nothing has
to be rendered and no AI model has to look at pictures.
"""

from __future__ import annotations

import sys

from clawkit import known
from clawkit.geometry import (
    EDGE, MIN_TEXT_HEIGHT, collide, collide_line, contrast, is_visible, items_on, one_inside_other, runs_through, shared_area,
    formulas_in, text_of,
)
from manim import Cross, Scene, config, interpolate_color
from manim.mobject.text.tex_mobject import SingleStringMathTex

from worker.facts import corrections, find_wrong

FAINT = 1.6  # words with less contrast than this disappear into what is behind them


def find_problems(scene: Scene) -> dict[tuple, str]:
    """Problems in the current frame, as {stable key: message}."""
    items = items_on(scene.mobjects)
    problems: dict[tuple, str] = {}
    half_w, half_h = config.frame_width / 2, config.frame_height / 2
    texts = [i for i in items if i.kind in ("text", "tick")]
    boxes = [i for i in items if i.kind == "box"]

    for item in items:
        x0, y0, x1, y1 = item.box
        over = {"left": -half_w - x0, "right": x1 - half_w, "bottom": -half_h - y0, "top": y1 - half_h}
        side, amount = max(over.items(), key=lambda kv: kv[1])
        fills_screen = x1 - x0 >= 2 * half_w and y1 - y0 >= 2 * half_h
        if item.kind != "tick" and amount > EDGE and not fills_screen:
            what = f'The text "{item.name}"' if item.kind == "text" else f"A {item.name}"
            problems["off", item.kind, item.name, side] = f"{what} goes {amount:.1f} units past the {side} edge of the screen."
        if item.kind == "text" and 0 < item.letter < MIN_TEXT_HEIGHT and any(c.isalnum() for c in item.name):
            problems["tiny", item.name] = f'The text "{item.name}" is too small to read.'

    for i, a in enumerate(boxes):
        for b in boxes[i + 1:]:
            if a.opaque and b.opaque and collide(a, b) and not one_inside_other(a, b):
                problems["boxes", round(a.box[0], 1), round(b.box[0], 1)] = "Two boxes overlap. Move them apart or make them smaller."

    for i, a in enumerate(texts):
        for b in texts[i + 1:]:
            if a.kind == b.kind == "tick":
                continue
            same_place = max(abs(p - q) for p, q in zip(a.box, b.box)) < 0.03 and a.name == b.name
            if not same_place and collide(a, b):
                key = tuple(sorted((a.name, b.name)))
                problems["overlap", *key] = f'The texts "{a.name}" and "{b.name}" overlap.'
        # A text on its own filled box is not disturbed by anything behind that box.
        behind = max((b.order for b in boxes if b.opaque and b.order < a.order and shared_area(a, b) > 0.95 * a.area), default=-1)
        for box in boxes:
            if box.order < behind:
                continue
            covered = shared_area(a, box) / a.area
            if box.opaque and box.order > a.order and covered > 0.25:
                problems["hidden", a.name] = f'The text "{a.name}" is hidden behind a {box.name}.'
            elif a.kind == "text" and 0.15 < covered < 0.9:
                problems["leak", a.name] = f'The text "{a.name}" crosses the edge of a {box.name}. Make the box bigger or move the text.'
        if a.kind == "text":
            # Lines below a filled shape cannot disturb the words on top of it.
            floor = max((i.order for i in items if i.order < a.order and i.kind in ("box", "shape")
                         and i.mob.get_fill_opacity() > 0.6 and shared_area(a, i) > 0.8 * a.area), default=-1)
            behind_words = _behind(a, items, getattr(getattr(scene, "camera", None), "background_color", config.background_color))
            if contrast(_color_of(a, behind_words), behind_words) < FAINT:
                problems["faint", a.name] = f'The text "{a.name}" has almost the same colour as what is behind it, so nobody can read it.'
            for line in items:
                width = a.box[2] - a.box[0]  # a line as short as the text may be there to strike it out
                long = max(line.box[2] - line.box[0], line.box[3] - line.box[1]) > 2.5 * width
                if long and line.order > floor and not isinstance(line.mob, Cross) and runs_through(line, a):
                    problems["struck", a.name] = f'A {line.name} runs through the text "{a.name}". Move the text next to it.'
    return problems


def _has_picture(mobjects) -> bool:
    """True if there is more on screen than words. A formula counts as a picture, the dots of a list do not."""
    return any(isinstance(i.mob, SingleStringMathTex) if i.kind == "text" else max(i.box[2] - i.box[0], i.box[3] - i.box[1]) > 0.4
               for i in items_on(mobjects))


def _behind(text, items, color):
    """The colour behind a text: the background of the scene with every filled shape on top of it."""
    for item in items:
        if item.order < text.order and item.kind in ("box", "shape") and shared_area(text, item) > 0.8 * text.area:
            if opacity := item.mob.get_fill_opacity():
                color = interpolate_color(color, item.mob.get_fill_color(), min(opacity, 1))
    return color


def _color_of(text, behind):
    letter = next((m for m in text.mob.get_family() if is_visible(m)), text.mob)
    filled = letter.get_fill_opacity() > 0.05
    color, opacity = (letter.get_fill_color(), letter.get_fill_opacity()) if filled else (letter.get_stroke_color(), letter.get_stroke_opacity())
    return interpolate_color(behind, color, min(opacity, 1))


class Inspector:
    """Hooks into ``play`` and ``wait`` and remembers problems that stay on screen."""

    def __init__(self, source_file: str):
        self.source_file = source_file
        self.seen: dict[tuple, dict] = {}
        self.plays = 0
        self.blank = 0.0
        self.pictures = False
        self.corrections: list[tuple[str, str]] = []  # wrong results of sums, with the right number
        self._last = 0.0

    def _line(self) -> int | None:
        frame = sys._getframe(2)
        while frame:
            if frame.f_code.co_filename == self.source_file:
                return frame.f_lineno
            frame = frame.f_back
        return None

    def after(self, scene: Scene, animated: bool) -> None:
        now = float(scene.time)
        self.plays += animated
        if not any(is_visible(m) for top in scene.mobjects for m in top.get_family()):
            self.blank += now - self._last
        self.pictures = self.pictures or _has_picture(scene.mobjects)
        problems = find_problems(scene) | self._covered_words(scene)
        for message in find_wrong([text_of(i.mob) for i in items_on(scene.mobjects) if i.kind == "text" and not isinstance(i.mob, SingleStringMathTex)],
                                  formulas_in(scene.mobjects), known.things):
            problems["fact", message] = message
        self.corrections += [c for c in corrections(formulas_in(scene.mobjects)) if c not in self.corrections]
        for note in getattr(scene, "claw_notes", []):
            problems["stale", note] = note
        for key, message in problems.items():
            entry = self.seen.setdefault(key, {"message": message, "time": round(now, 1), "line": self._line(), "count": 0})
            entry["count"] += 1
            entry["last"] = now
        self._last = now

    @staticmethod
    def _covered_words(scene: Scene) -> dict[tuple, str]:
        """Shapes drawn across the title or caption of a ClawScene."""
        found = {}
        for name, words in (("title", getattr(scene, "_title", None)), ("caption", getattr(scene, "_caption", None))):
            if words is None or words not in scene.mobjects:
                continue
            zone = items_on([words])
            others = [i for i in items_on([m for m in scene.mobjects if m is not words]) if i.kind in ("shape", "box")]
            for item in others:
                x0, y0, x1, y1 = item.box
                background = x1 - x0 >= config.frame_width and y1 - y0 >= config.frame_height
                if zone and not background and collide_line(item, zone[0]):
                    found["covers", name, item.name] = f"A {item.name} is drawn across the {name}. Keep pictures inside the main area."
        return found

    def install(self) -> None:
        inspector, play, wait = self, Scene.play, Scene.wait

        def checked_play(scene, *args, **kwargs):
            result = play(scene, *args, **kwargs)
            inspector.after(scene, True)
            return result

        def checked_wait(scene, *args, **kwargs):
            result = wait(scene, *args, **kwargs)
            inspector.after(scene, False)
            return result

        Scene.play, Scene.wait = checked_play, checked_wait

    def report(self, duration: float) -> list[dict]:
        """Problems that were on screen for at least two steps, or in the last frame."""
        issues = [
            {"kind": key[0], "message": e["message"], "time": e["time"], "line": e["line"]}
            for key, e in self.seen.items() if e["count"] > 1 or e["last"] >= duration - 0.01
        ]
        if not self.plays:
            issues.append({"kind": "static", "message": "Nothing is animated. Use self.play(...).", "time": 0, "line": None})
        elif not self.pictures:
            issues.append({"kind": "words", "message": "The video only shows words. Show the idea with steps([...]), cycle([...]), row(ball(...), box(...)), "
                           "a chart, or shapes that move.", "time": 0, "line": None})
        if self.blank > 2:
            issues.append({"kind": "blank", "message": f"The screen is empty for {self.blank:.0f} seconds.", "time": 0, "line": None})
        if duration < 4:
            issues.append({"kind": "short", "message": f"The video is only {duration:.1f} seconds long. Add steps and waits.", "time": 0, "line": None})
        if duration > 90:
            issues.append({"kind": "long", "message": f"The video is {duration:.0f} seconds long. Keep it under 60.", "time": 0, "line": None})
        return issues


__all__ = ["Inspector", "find_problems"]
