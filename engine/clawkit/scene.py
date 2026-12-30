"""ClawScene: a Manim scene that keeps the screen tidy."""

from __future__ import annotations

import dis
import sys
from pathlib import Path

import numpy as np
from manim import (
    DOWN, LEFT, RIGHT, UP, AddTextLetterByLetter, Animation, AnimationGroup, Circumscribe, Create, DrawBorderThenFill,
    FadeIn, FadeOut, FadeTransform, GrowFromPoint, Indicate, LaggedStart, MathTex, Mobject, ReplacementTransform, Scene,
    ShrinkToCenter, Text, Transform, TransformMatchingShapes, VGroup, VMobject, Write, config, there_and_back,
)
from manim.mobject.mobject import _AnimationBuilder

from . import known, sound, theme
from .cast import cast_in, doing_in
from .figures import Act, StickFigure, figures_in, speech, walk
from .film import Film, FilmCamera, View
from .geometry import Item, is_visible, items_on, shared_area, text_of, words_in
from .layout import fit, fit_picture, is_square, regions, side_by_side, wrapped_text
from .parts import Listed
from .pictures import has_picture
from .tidy import forgiving, settle

_MOVES = {"shift", "move_to", "next_to", "rotate", "scale", "to_edge", "to_corner", "align_to", "set_x", "set_y"}
_DRAWN = (Create, DrawBorderThenFill)
_ENTRANCES = (Create, FadeIn, DrawBorderThenFill, GrowFromPoint, AddTextLetterByLetter)  # Write is a DrawBorderThenFill


def _darken_white(mob: Mobject) -> None:
    """Manim draws lines white unless told otherwise. On white paper they become dark."""
    for part in mob.family_members_with_points():
        if has_picture(part) or not isinstance(part, VMobject):
            continue
        if part.get_stroke_width() and part.get_stroke_color().to_hex().upper() == "#FFFFFF":
            part.set_stroke(theme.INK, family=False)
        if part.get_fill_opacity() and part.get_fill_color().to_hex().upper() == "#FFFFFF" and part.z_index == 0:
            part.set_fill(theme.INK, family=False)
_EXITS = (FadeOut, ReplacementTransform, FadeTransform, ShrinkToCenter)  # afterwards the object is gone or something else


class ClawScene(Scene):
    """Use ``title``, ``say``, ``show``, ``change``, ``highlight`` and ``wipe``.

    The screen has a title at the top, a caption at the bottom and a main area between
    them. The main area can be split into "left" and "right". Showing something new in an
    area first removes what was there, so nothing overlaps or gets left behind.
    """

    on_moment = None  # called with the number of each sentence, right before the next one
    on_caption = None  # called when a sentence has just appeared
    travels = None  # a list for the small things on their way, which only the still pictures of a check show

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("camera_class", FilmCamera)
        super().__init__(*args, **kwargs)
        self.view = self.camera.view = View()
        self.film = Film(self)
        self.camera.clock = lambda: self.time

    def setup(self) -> None:
        self.view.rest()
        self.camera.background_color = theme.BACKGROUND
        known.forget()
        known.presenter = False
        known.pace, known.labels = 1.0, True
        self._waits = False
        self._title: Mobject | None = None
        self._bubble: Mobject | None = None  # what a stick figure is saying
        self._caption: Mobject | None = None
        self._read_until = 0.0  # when the caption has been read
        self._speaks_until = 0.0  # when the voice has finished the sentence
        self._in_a_row = 0  # animations since the last caption
        self._seen_until = 0.0  # when the words in the picture have been read
        self._captions_lead = self._says_first()
        self._ever: dict[int, Mobject] = {}  # everything that was visible at some time
        self._shown: dict[int, Mobject] = {}  # what was visible after the last animation
        self._cleared: dict[int, Mobject] = {}  # keeps the objects alive, so ids stay unique
        self.claw_notes: list[str] = []
        self._moments: set[int] = set()
        self._stage = None
        self._pictures = 0
        self.claw_said: list[dict] = []  # every title, caption and speech bubble: line, text, kind, who, start

    @staticmethod
    def _line() -> int:
        """The line of the scene file that is running now."""
        frame = sys._getframe(1)
        while frame and frame.f_globals.get("__name__") != "claw_scene":  # the name the worker gives a scene file
            frame = frame.f_back
        return frame.f_lineno if frame else 0

    def _remember_words(self, content, kind: str, who: str = "") -> None:
        text = words_in(content) if isinstance(content, Mobject) else " ".join(str(content).split())
        self.claw_said.append({"line": self._line(), "text": text, "kind": kind, "who": who, "start": 0.0})

    def _speak(self) -> float:
        """Start the sound of the newest sentence, if this video has a voice. Returns its length."""
        sentence = self.claw_said[-1]
        sentence["start"] = round(self.time, 2)
        number = self._sentences() - 1
        self._moment(number - 1)  # the sentence before has now been read
        if number >= len(known.speech):
            return 0.0
        sound = known.speech[number]
        self.add_sound(sound["file"])
        self._speaks_until = self.time + sound["seconds"]
        return sound["seconds"] + 0.35  # a short breath before the next sentence

    def hear(self, name: str | None, after: float = 0.0) -> None:
        """A sound effect, from now on or a little later. While somebody speaks, it stays far behind the voice, and in the pauses it comes forward."""
        if known.sounds and name:
            spoken = self.time + after < self._speaks_until
            self.add_sound(str(sound.make(name, Path(config.media_dir) / "sounds")), time_offset=after * known.pace, gain=-16 if spoken else -6 if known.speech else None)

    def _sentences(self) -> int:
        return sum(s["kind"] != "title" for s in self.claw_said)

    def _moment(self, number: int) -> None:
        """Everything that belongs to one sentence is on screen. The worker takes a picture for the checker here."""
        if self.on_moment and number >= 0 and number not in self._moments:
            self._moments.add(number)
            self.on_moment(number)

    def _caption_leaves(self, leaving: list[Mobject]) -> list[Mobject]:
        """A caption belongs to the picture on screen, so it leaves with it. Otherwise the next picture would
        appear under the wrong sentence. The last caption stays."""
        if self._captions_lead or self._stage or self._caption is None or self._line() >= self._last_words:
            return []
        gone = {id(part) for m in leaving for part in m.get_family()}
        drawn = self._drawn()
        if not drawn or any(is_visible(part) and id(part) not in gone for m in drawn for part in m.get_family()):
            return []  # something stays, so the picture only changes
        self._moment(self._sentences() - 1)
        caption, self._caption = self._caption, None
        return [caption]

    def _says_first(self) -> bool:
        """True if each caption comes before its picture: say, show, say, show.

        Usually the picture comes first, and the caption belongs to what is already on screen.
        A scene that opens with a caption and also closes with one only has an introduction.
        """
        # A scene can be split into steps, each with its own method. They run in the order they are written.
        parts = sorted((f for f in vars(type(self)).values() if hasattr(f, "__code__")), key=lambda f: f.__code__.co_firstlineno)
        calls = [i for part in parts for i in dis.get_instructions(part)
                 if i.opname in ("LOAD_ATTR", "LOAD_METHOD") and i.argval in ("say", "show", "play", "change", "talk")]
        self._last_words = max((i.positions.lineno or 0 for i in calls if i.argval in ("say", "talk")), default=0)
        order = [i.argval for i in calls]
        return bool(order) and order[0] == "say" and order[-1] != "say"

    def get_moving_mobjects(self, *animations) -> list[Mobject]:
        """If somebody lives in the picture, or the camera moves or is close, everything has to be drawn again for every picture."""
        if not self.view.whole or known.world and not known.world["film"].still or cast_in(self.mobjects) or any(a.mobject is self.view for a in self._flatten(animations)):
            return list(self.mobjects)
        return super().get_moving_mobjects(*animations)

    def should_update_mobjects(self) -> bool:
        """Characters breathe and blink while nothing else happens."""
        if known.world and not known.world["film"].still or cast_in(self.mobjects):
            self.animations[0].is_static_wait = False
            return True
        return super().should_update_mobjects()

    def update_self(self, dt: float) -> None:
        """After everything has moved, everybody takes the pose that belongs to this moment."""
        super().update_self(dt)
        there = cast_in(self.mobjects)
        self._pictures += 1
        moved = {id(m) for a in self._flatten(self.animations or []) if a.mobject is not None and there and type(a).__name__ not in ("Wait", "Does") for m in a.mobject.get_family()}
        for somebody in there:
            if somebody.can_fly and (somebody.time == 0 or self._pictures % 8 == 0):
                somebody.aloft = self._in_the_air(somebody)
            somebody.busy = id(somebody) in moved
            somebody.live(dt)

    def _in_the_air(self, bird: Mobject) -> bool:
        """A bird with nothing below its feet has to fly."""
        foot, own = bird.frame.points[4], {id(m) for m in bird.get_family()}
        if foot[1] < regions()["main"].bottom + 0.7:
            return False
        for m in self.mobjects:
            for part in m.submobjects if any(id(p) in own for p in m.get_family()) else [m]:
                if part is self.view or not part.has_points() and not part.submobjects or any(id(p) in own for p in part.get_family()):
                    continue
                if part.get_left()[0] < foot[0] < part.get_right()[0] and -0.6 < part.get_top()[1] - foot[1] < 0.6:
                    return False
        return True

    def _act_out(self, sentence: str) -> None:
        """"The cat sleeps" - so it does."""
        named = [(f"{a.name} {a.look} {a.label}", a.thing) for a in self._stage.actors.values()] if self._stage else [(m.claw_drawn, m) for m in self.mobjects if getattr(m, "claw_drawn", None)]
        for words, thing in named:
            if (cast := cast_in([thing])) and (what := doing_in(sentence, words)):
                for somebody in cast:
                    somebody.do(what, 2.4)

    def play(self, *animations, **kwargs) -> None:
        """Manim's ``play``, plus three safety nets: new labels avoid old ones, nothing leaves before
        it could be read, and an object that was cleared earlier is reported if it comes back."""
        # A photo cannot be drawn stroke by stroke, so it fades in.
        animations = tuple(FadeIn(a) if isinstance(a, Mobject) else FadeIn(a.mobject) if isinstance(a, _DRAWN) and has_picture(a.mobject) else a
                           for a in animations)
        # Drawings would melt into a mess of shapes, so one leaves while the other arrives.
        animations = tuple(part for a in animations for part in (
            (FadeOut(a.mobject, scale=0.8), FadeIn(a.target_mobject, scale=0.8))
            if type(a) is ReplacementTransform and (has_picture(a.mobject) or has_picture(a.target_mobject)) else (a,)))
        for act in self._flatten(animations):
            if self._bubble is not None and isinstance(act, Act) and act.mobject is self._bubble.speaker:
                if act.travels:
                    self._hush()
                else:
                    act.carries = self._bubble
        # Bringing in something that is already there would only make it flicker.
        kept = tuple(a for a in animations if not (isinstance(a, _ENTRANCES) and self._is_shown(a.mobject)))
        if animations and not kept:
            return
        animations = kept
        new = [a.mobject for a in self._flatten(animations) if isinstance(a, _ENTRANCES)
               and a.mobject is not None and not self._is_shown(a.mobject)]
        if theme.is_light():
            for mob in new:
                _darken_white(mob)
        if new:
            settle(new, self.mobjects, regions()["main"])
        for animation in animations:
            if isinstance(animation, _AnimationBuilder) and self._stands_still(animation):
                self.claw_notes.append(
                    f"{self._call(animation)} moves a {type(animation.mobject).__name__} by 0, so nothing happens. "
                    "Work out the distance from the places of the objects, or use fall(thing, ground).")
            mob = getattr(animation, "mobject", None)
            leaving = isinstance(animation, FadeOut)
            if mob is not None and not leaving and id(mob) in self._cleared and mob not in self.mobjects:
                self.claw_notes.append(
                    f"A {type(mob).__name__} is animated after show() already cleared it, so it appears alone. "
                    'Animate it before the next show(), or keep both pictures with show(a, "left") and show(b, "right").')
        leaving = [a.mobject for a in self._flatten(animations) if (isinstance(a, _EXITS) or type(a) is Transform) and a.mobject is not None]
        captions = tuple(FadeOut(m) for m in self._caption_leaves(leaving)) if leaving else ()
        if captions or any(isinstance(a, FadeOut) for a in self._flatten(animations)):
            self.finish_looking()
        elif new and not self._captions_lead and self._drawn() and self._stage is None:  # on a stage, next_step() says when
            self.finish_reading()  # something new belongs to the next caption, not to the one still being read
            self._moment(self._sentences() - 1)
        self._in_a_row += 1
        if self._in_a_row > 5 and "run_time" not in kwargs and all(getattr(a, "run_time", 1) == 1 for a in animations):
            kwargs["run_time"] = 0.35  # many small steps in a loop, such as one for each number up to 30
        super().play(*animations, *captions, **kwargs)
        self._look_at(new)
        self._shown = {id(m): m for top in self.mobjects for m in top.get_family() if is_visible(m)}
        self._ever |= self._shown
        known.presenter = len({id(f) for m in self._drawn() for f in figures_in(m)}) == 1

    def pace(self, factor: float) -> None:
        """More than 1 is slower, less than 1 is faster. The voice always speaks as it does."""
        known.pace = min(2.0, max(0.5, float(factor)))

    def labels(self, on: bool) -> None:
        """Without them, the drawings stand there without their names."""
        known.labels = bool(on)

    def compile_animations(self, *args, **kwargs):
        animations = super().compile_animations(*args, **kwargs)
        if known.pace != 1.0 and not self._waits:
            for a in animations:
                a.run_time *= known.pace
        return animations

    def _is_shown(self, mob: Mobject | None) -> bool:
        """True if every visible part of the object was on screen after the last animation."""
        parts = [m for m in mob.get_family() if is_visible(m)] if mob is not None else []
        return bool(parts) and all(id(m) in self._shown for m in parts)

    @staticmethod
    def _call(builder: _AnimationBuilder) -> str:
        return ".animate" + "".join(f".{m.method.__name__}(...)" for m in builder.methods)

    @staticmethod
    def _stands_still(builder: _AnimationBuilder) -> bool:
        if not builder.methods or not {m.method.__name__ for m in builder.methods} <= _MOVES:
            return False
        before, after = builder.mobject.family_members_with_points(), builder.mobject.target.family_members_with_points()
        return len(before) == len(after) and all(a.points.shape == b.points.shape and np.allclose(a.points, b.points, atol=1e-3) for a, b in zip(before, after))

    @staticmethod
    def _flatten(animations):
        for animation in animations:
            if isinstance(animation, AnimationGroup):
                yield from ClawScene._flatten(animation.animations)
            else:
                yield animation

    def _clear(self, mobs: list[Mobject], run_time: float) -> None:
        if mobs:
            for mob in mobs:
                mob.clear_updaters()  # a picture that keeps redrawing itself cannot fade out
            self.play(*(FadeOut(m) for m in mobs), run_time=run_time)
            self._cleared.update((id(part), part) for m in mobs for part in m.get_family())

    # -- text --------------------------------------------------------------------------

    @forgiving
    def title(self, content: str) -> Mobject:
        """Show or replace the title."""
        self._remember_words(content, "title")
        area = regions()["title"]
        new = self._fixed(fit(wrapped_text(content, theme.TITLE * (0.8 if is_square() else 1), area.width, color=theme.INK, font=theme.FONT, weight="BOLD"), area))
        old, self._title = self._title, new
        self._swap_words(old, new)
        return new

    @forgiving
    def say(self, content: str) -> Mobject:
        """Show or replace the caption. Waits until the previous caption could be read."""
        self._remember_words(content, "say")
        self.finish_reading()
        if self._captions_lead:
            self._wait_until(self._seen_until)
        area = regions()["caption"]
        new = self._fixed(fit(wrapped_text(content, theme.BODY * (0.85 if is_square() else 1), area.width, color=theme.INK, font=theme.FONT), area))
        old, self._caption = self._caption, new
        spoken = self.time + self._speak()
        self._swap_words(old, new)
        self._act_out(str(content))
        self._in_a_row = 0
        self._read_until = max(spoken, self.time + known.pace * max(1.2, 0.3 * len(words_in(new).split())))
        if self.on_caption:
            self.on_caption()
        return new

    @staticmethod
    def _fixed(words: Mobject) -> Mobject:
        """The camera does not move these."""
        for part in words.get_family():
            part.claw_fixed = True
        return words

    def _swap_words(self, old: Mobject | None, new: Mobject) -> None:
        """One text leaves before the next arrives, so two sentences never blur together."""
        if old is not None:
            super().play(FadeOut(old), run_time=0.2)
        super().play(FadeIn(new), run_time=0.4)

    def _look_at(self, mobs: list[Mobject], at_least: float = 0.0) -> None:
        """Remember how long new words in the picture need."""
        count = sum(len(words_in(m).split()) for m in mobs)
        self._seen_until = max(self._seen_until, self.time + max(at_least, min(4.0, 0.25 * count)))

    def _wait_until(self, moment: float) -> None:
        left, self._waits = moment - self.time, True  # these moments are worked out already
        if left > 0.7 and self._stage is not None and self._stage.can_drift():
            super().play(self.film.drift(left), *self._stage.alive(left))
        elif left > 0.05:
            self.wait(left)
        self._waits = False

    def finish_reading(self) -> None:
        self._wait_until(self._read_until)

    def finish_looking(self) -> None:
        """Before a picture leaves: its own words are read, and so is the caption that belongs to it."""
        self._wait_until(self._seen_until if self._captions_lead else max(self._seen_until, self._read_until))

    @forgiving
    def talk(self, figure: Mobject, words: str) -> Mobject | None:
        """A stick figure says something in a speech bubble. It replaces the bubble before."""
        speakers = figures_in(figure) if isinstance(figure, Mobject) else []
        if not speakers:
            raise ValueError("Only a stick_figure() can talk: self.talk(person, \"Hello!\"). Use self.say(\"...\") for captions.")
        self._remember_words(words, "talk", str(id(speakers[0])))
        self.finish_reading()
        self._hush()
        if not self._is_shown(speakers[0]):
            self.show(figure)
        around = [m for m in self._drawn() if not figures_in(m)] + [f for m in self._drawn() for f in figures_in(m)]
        self._bubble = speech(speakers[0], words, around, regions()["main"])
        spoken = self.time + self._speak()
        super().play(FadeIn(self._bubble, scale=0.8), run_time=0.4)
        self._in_a_row = 0
        self._read_until = max(self._read_until, spoken, self.time + max(1.2, 0.3 * len(words_in(self._bubble).split())))
        return self._bubble

    def _hush(self) -> None:
        """Remove the speech bubble, once it was read."""
        bubble, self._bubble = self._bubble, None
        if bubble is not None and bubble in self.mobjects:
            self.finish_reading()
            super().play(FadeOut(bubble), run_time=0.2)

    # -- pictures ----------------------------------------------------------------------

    def _drawn(self) -> list[Mobject]:
        """Everything visible except the title and caption. Trackers are not pictures."""
        keep = {id(m) for m in (self._title, self._caption) if m is not None}
        return [m for m in self.mobjects
                if id(m) not in keep and isinstance(m, VMobject) and m.family_members_with_points()]

    def _in_area(self, where: str) -> list[Mobject]:
        """What has to go before a new picture is shown there. "main" replaces everything."""
        if where == "main":
            return self._drawn()
        area, other = regions()[where], regions()["right" if where == "left" else "left"]
        across = area.top == other.top
        middle = (area.right + other.left) / 2 if across else (area.top + other.bottom) / 2
        found = []
        for mob in self._drawn():
            low, high = (mob.get_left()[0], mob.get_right()[0]) if across else (mob.get_bottom()[1], mob.get_top()[1])
            size = max(high - low, 1e-6)
            on_low_side = min(max(middle - low, 0) / size, 1)
            share = on_low_side if (area.center[0 if across else 1] < middle) else 1 - on_low_side
            if share > 0.3:
                found.append(mob)
        return found

    @forgiving
    def show(self, mob: Mobject, where: str | None = None, animation: Animation | None = None) -> Mobject:
        """Put an object in an area ("main", "left" or "right") and animate it in.

        Without an area it takes the whole main area. Only a person who is there steps aside and stays.
        """
        from .parts import text

        mob = text(mob) if isinstance(mob, str) else VGroup(*mob) if isinstance(mob, (list, tuple)) else mob
        if isinstance(where, Mobject):  # show(a, b): put them next to each other
            self.show(mob, "left")
            return self.show(where, "right")
        if where is None and not figures_in(mob) and self._make_room():
            where = "right"
        where = "main" if where in (None, "center", "middle", "full") else where
        if where not in ("main", "left", "right"):
            raise ValueError(f'where must be "main", "left" or "right", not {where!r}')
        belongs_to = getattr(mob, "claw_part_of", None)
        if isinstance(belongs_to, Mobject) and self._is_shown(belongs_to):  # a label or a dot joins its picture
            self.play(animation or FadeIn(mob))
            return mob
        self._clear([m for m in self._in_area(where) if m is not mob], 0.5)
        for part in mob.get_family():
            self._cleared.pop(id(part), None)
        fit_picture(mob, regions()[where])
        if figures_in(mob):  # people stand at the bottom, so there is room for what they say
            mob.align_to([0, regions()[where].bottom, 0], DOWN)
        settle([mob], [m for m in (self._title, self._caption) if m is not None], regions()["main"])
        self.play(animation or (mob.claw_enter() if hasattr(mob, "claw_enter") else self._entrance(mob)))
        self._look_at([mob], at_least=1.0)
        return mob

    def next_step(self) -> None:
        """The caption was read and leaves, because what comes now belongs to the next one."""
        self.finish_looking()
        self._moment(self._sentences() - 1)
        if self._stage is not None:
            self._stage.step += 1
        if self._caption is not None:
            caption, self._caption = self._caption, None
            super().play(FadeOut(caption), run_time=0.25)

    @property
    def stage(self):
        """A stage where things stand, move and change by themselves: self.stage.add("bank", at="left")."""
        if self._stage is None:
            from .stage import Stage

            self._stage = Stage(self)
        return self._stage

    def _make_room(self) -> bool:
        """If one person is on screen, let them step to the left side, to present what comes next."""
        people = [f for m in self._drawn() for f in figures_in(m)]
        if len(people) != 1:
            return False
        person, area = people[0], regions()["left"]
        if not area.contains(person.get_center()):
            self._hush()
            if side_by_side():
                self.play(walk(person, RIGHT * (area.center[0] - person.get_center()[0])))
            else:
                self.play(person.animate.move_to(area.center).align_to([0, area.bottom, 0], DOWN), run_time=0.8)
        return True

    @staticmethod
    def _entrance(mob: Mobject) -> Animation:
        if isinstance(mob, (Text, MathTex)) or hasattr(mob, "claw_text"):
            return Write(mob, run_time=1.2)
        if isinstance(mob, StickFigure):
            return FadeIn(mob, run_time=0.8)
        if isinstance(mob, VMobject) and not mob.submobjects:
            return Create(mob, run_time=1)
        if 1 < len(mob.submobjects) <= 8:
            return LaggedStart(*(FadeIn(m, shift=UP * 0.15) for m in mob.submobjects), lag_ratio=0.35, run_time=1.6)
        return FadeIn(mob, run_time=1)

    def change(self, old: Mobject, new: Mobject) -> Mobject:
        """Turn one object into another in the same place."""
        area = next((regions()[n] for n in ("left", "right")
                     if abs(old.get_center()[0] - regions()[n].center[0]) < 0.6
                     and abs(old.get_center()[1] - regions()[n].center[1]) < 0.6), None)
        if area is not None:
            fit(new, area)
        else:
            main = regions()["main"]
            scale = min(1, main.width / max(new.width, 1e-6), main.height / max(new.height, 1e-6))
            new.scale(scale).move_to(old)
        both_formulas = isinstance(old, MathTex) and isinstance(new, MathTex)
        self.finish_looking()
        if has_picture(old) or has_picture(new):  # drawings do not melt into each other, one gives way to the next
            super().play(FadeOut(old, scale=0.8), *(FadeOut(m) for m in self._caption_leaves([old])), run_time=0.4)
            self._cleared.update((id(part), part) for part in old.get_family())
            super().play(FadeIn(new, scale=0.8), run_time=0.6)
            self._shown = {id(m): m for top in self.mobjects for m in top.get_family() if is_visible(m)}
            self._ever |= self._shown
        else:
            self.play((TransformMatchingShapes if both_formulas else ReplacementTransform)(old, new),
                      *(FadeOut(m) for m in self._caption_leaves([old])), run_time=1.2)
        self._look_at([new], at_least=1.0)
        return new

    @forgiving
    def highlight(self, mob: Mobject, color=None) -> None:
        """Draw attention to an object that is already on screen."""
        color = color or theme.ACCENTS[1]
        big = mob.width > 4 or mob.height > 2.5
        if big:
            self.play(Circumscribe(self._with_neighbours(mob), color=color, fade_out=True))
        elif has_picture(mob):  # a drawing keeps its own colours
            self.play(mob.animate(rate_func=there_and_back, run_time=1).scale(1.18))
        else:
            self.play(Indicate(mob, color=color, scale_factor=1.15))

    def _with_neighbours(self, mob: Mobject, gap: float = 0.15) -> Mobject:
        """The object and the labels a frame around it would cut through, such as the number on a bar."""
        texts = [i for i in items_on(self._drawn()) if i.kind == "text"]
        group = [mob]
        for _ in range(3):
            around = VGroup(*group)
            (x0, y0, _), (x1, y1, _) = around.get_corner(DOWN + LEFT), around.get_corner(UP + RIGHT)
            frame = Item("shape", "frame", (x0 - gap, y0 - gap, x1 + gap, y1 + gap))
            cut = [i.mob for i in texts if 0 < shared_area(i, frame) < 0.98 * i.area and i.mob not in group]
            if not cut:
                break
            group += cut
        return VGroup(*group) if len(group) > 1 else mob

    @forgiving
    def wipe(self) -> None:
        """Clear everything except the title."""
        self.finish_reading()
        gone = self._drawn() + ([self._caption] if self._caption else [])
        self._caption = None
        self._clear(gone, 0.6)

    def _half_shown(self) -> list[str]:
        """Words of ready-made pictures that never appeared, although the rest of the picture did."""
        missing = []
        for thing in known.things:
            if isinstance(thing, Listed) or hasattr(thing, "claw_whole"):
                texts = [i.mob for i in items_on([thing]) if i.kind == "text"]
                seen = [any(id(m) in self._ever for m in t.get_family()) for t in texts]
                if any(seen) or any(id(m) in self._ever for m in thing.get_family()):
                    missing += [text_of(t) for t, s in zip(texts, seen) if not s]
        return list(dict.fromkeys(missing))

    def tear_down(self) -> None:
        if missing := self._half_shown():
            words = ", ".join(f'"{w}"' for w in missing[:6])
            self.claw_notes.append(f"These parts of a picture are never shown: {words}. Bring in every part, or show the whole picture with self.show(...).")
        if shot := self.film.whole(1.4):  # at the end, one sees everything once more
            super().play(*shot)
        self._wait_until(max(self._read_until, self._seen_until))
        self._moment(self._sentences() - 1)
        self.wait(1)

