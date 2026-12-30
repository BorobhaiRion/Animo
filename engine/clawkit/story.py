"""A little cartoon that explains something: characters with faces, speech bubbles, bangs and confetti, in a colourful place.

The AI only says who does what to whom, how they feel and what they shout. Where they stand, how they move and how it looks is worked out here.
Like the pictures in ``explain.py``, a story knows its own moments: ``go(scene, 0)``, ``go(scene, 1)`` and so on, one for each sentence.
"""

from __future__ import annotations

import numpy as np
from manim import (
    DOWN, LEFT, ORIGIN, PI, RIGHT, UP, Animation, Arc, Circle, Ellipse, FadeIn, FadeOut, GrowFromCenter, GrowFromPoint, LaggedStart, Line, ManimColor, Polygon, Rectangle, Rotate, RoundedRectangle, Text, VGroup, linear, smooth, there_and_back, wiggle,
)
from manim.utils.rate_functions import ease_in_back, ease_in_cubic, ease_out_back, ease_out_bounce, ease_out_cubic

from clawkit_words import colour_in, drawing_for

from . import film, pictures, theme
from .cast import Character, cast_in, who
from .icons import icon
from .layout import building_area, wrapped_text

DOES = ("comes", "talks", "crashes", "hits", "chases", "eats", "throws", "hugs", "rises", "sinks", "grows", "shrinks", "explodes", "becomes", "multiplies", "dances", "faints", "flies away", "shakes", "sleeps")
FEELS = ("happy", "sad", "scared", "angry", "surprised", "proud", "in love", "sleepy", "calm")
SIZES = {"small": 0.62, "medium": 0.85, "big": 1.12}
_DARK, _PAPER = ManimColor("#1B1B2F"), ManimColor("#FFFFFF")
_BANG = {"hits": "BONK!", "eats": "CHOMP!", "explodes": "BOOM!", "crashes": "CRASH!"}
_SAYS = {"happy": "waves", "proud": "cheers", "angry": "refuses", "sad": "cries", "scared": "shakes", "surprised": "shrugs", "in love": "hugs"}
_SIGN = {"sad": "droplet", "scared": "sweat-droplets", "angry": "anger-symbol", "surprised": "red-exclamation-mark", "proud": "glowing-star", "in love": "red-heart", "sleepy": "zzz", "happy": "sparkles"}
# These have a face already, or a whole body. Two more eyes on a dog would be strange.
_ALIVE = frozenset(
    "ant alien alien-monster artist astronaut baby baby-angel baby-chick badger bat bear beaver beetle bird bison black-cat blackbird blowfish boar boy bug butterfly cat chicken child chipmunk clown-face cockroach construction-worker cook cow crab cricket "
    "crocodile deer detective dodo dog dolphin donkey dove dragon duck eagle elephant ewe factory-worker farmer firefighter firefly fish flamingo fly fox frog front-facing-baby-chick ghost giraffe girl goat goblin goose gorilla guard guide-dog hamster "
    "hatching-chick health-worker hedgehog hippopotamus honeybee horse human-head jack-o-lantern jellyfish judge kangaroo koala lady-beetle leopard lion lizard llama lobster mammoth man mechanic microbe monkey moose mosquito mouse mrs-claus mx-claus ninja "
    "octopus office-worker ogre orangutan otter owl ox oyster panda parrot peacock penguin phoenix-bird pig pilot polar-bear police-officer poodle prince princess rabbit raccoon ram rat rhinoceros robot rooster santa-claus sauropod scientist scorpion seal "
    "service-dog shark shrimp singer skier skull skull-and-crossbones skunk sloth snail snake snowboarder snowman snowman-without-snow spider spouting-whale squid student sun-with-face swan t-rex tadpole teacher technologist teddy-bear tiger troll tropical-fish turkey "
    "turtle two-hump-camel camel unicorn water-buffalo whale wind-face wolf woman worm zebra statue-of-liberty moai nesting-dolls eyes eye busts-in-silhouette bust-in-silhouette family-tree people-hugging breast-feeding".split())


def _alive(drawing: str | None) -> bool:
    return drawing is None or drawing in _ALIVE or "face" in drawing.split("-") or drawing.startswith("person") or drawing.endswith("-monkey")


def _photo(mob) -> bool:
    return any(hasattr(m, "claw_filling") for m in mob.get_family())


def _face(feels: str, size: float, toward=None) -> VGroup:
    """Googly eyes and a mouth. ``size`` is the width of both eyes together. ``toward`` is where they look."""
    r = size / 4
    wide = {"scared": 1.18, "surprised": 1.25, "sleepy": 0.8}.get(feels, 1.0)
    look = {"scared": [0.25, 0, 0], "sad": [0, -0.35, 0], "proud": [0, 0.3, 0], "in love": [0, 0.15, 0], "angry": [0, -0.1, 0], "deadpan": [0, 0, 0]}.get(feels, [0.12, 0.05, 0])
    if toward is not None and feels != "sleepy":
        look = 0.38 * np.array([*toward[:2], 0]) / max(np.linalg.norm(toward[:2]), 1e-6)
    eyes = VGroup()
    for side in (-1, 1):
        middle = np.array([side * r * 1.02, 0, 0])
        if feels == "sleepy":
            eyes.add(Arc(radius=r * 0.7, start_angle=PI, angle=PI, stroke_width=18 * size, color=_DARK).move_to(middle))
            continue
        white = Circle(radius=r * wide, stroke_width=5 * size, color=_DARK).set_fill(_PAPER, 1).move_to(middle)
        dot = Circle(radius=r * (0.42 if feels in ("scared", "surprised") else 0.56), stroke_width=0).set_fill(_DARK, 1).move_to(middle + r * np.array(look))
        glint = Circle(radius=r * 0.16, stroke_width=0).set_fill(_PAPER, 1).move_to(dot.get_center() + r * np.array([0.18, 0.2, 0]))
        eyes.add(VGroup(white, dot, glint))
        if feels in ("angry", "sad", "scared"):
            tilt = side * (0.45 if feels == "angry" else -0.4)
            eyes.add(Line(LEFT * r * 0.85, RIGHT * r * 0.85, stroke_width=22 * size, color=_DARK).rotate(tilt).move_to(middle + UP * r * (1.0 if feels == "angry" else 1.45)))
    below = DOWN * r * 2.05
    if feels == "deadpan":  # it looks straight at us and says nothing
        mouth = Line(LEFT * r * 0.75, RIGHT * r * 0.75, stroke_width=16 * size, color=_DARK)
    elif feels in ("happy", "proud", "in love"):
        mouth = VGroup(Arc(radius=r * 0.95, start_angle=PI, angle=PI, stroke_width=0).set_fill(ManimColor("#B3263B"), 1), Arc(radius=r * 0.95, start_angle=PI, angle=PI, stroke_width=9 * size, color=_DARK))
        mouth[0].add_line_to(mouth[0].points[0])
    elif feels in ("surprised", "scared"):
        mouth = Ellipse(width=r * 0.95, height=r * (1.25 if feels == "scared" else 1.0), stroke_width=6 * size, color=_DARK).set_fill(ManimColor("#5A1020"), 1)
    elif feels == "sad":
        mouth = Arc(radius=r * 0.8, start_angle=0.15 * PI, angle=0.7 * PI, stroke_width=16 * size, color=_DARK)
    elif feels == "angry":
        mouth = Arc(radius=r * 1.3, start_angle=0.28 * PI, angle=0.44 * PI, stroke_width=18 * size, color=_DARK)
    else:
        mouth = Arc(radius=r * 0.9, start_angle=1.2 * PI, angle=0.6 * PI, stroke_width=14 * size, color=_DARK)
    return VGroup(eyes, mouth.move_to(below))


class _Character:
    def __init__(self, name: str, draw: str, size: str = "medium"):
        self.name, self.size = name, SIZES.get(size, SIZES["medium"])
        self.put_on(draw)
        self.here, self.fallen, self.fresh = False, False, False
        self.spot = ORIGIN.copy()  # where its feet are
        self.face: VGroup | None = None
        self.group = VGroup(self.thing)
        self.height, self.feels, self.tilt, self.turned = 1.0, "calm", 1, PI / 2

    def put_on(self, draw: str) -> None:
        self.drawing = None if pictures.exists(draw) else drawing_for(draw) or drawing_for(self.name)
        if pictures.exists(draw):
            self.thing = pictures.picture(draw)
        elif who(draw) or (self.drawing or "").startswith("person"):  # "human body" is somebody too
            self.thing = Character(draw if who(draw) else "person", 1.0, self.name)
            self.thing.aloft = self.drawing in film._FLIES
        elif self.drawing:
            self.thing = icon(self.drawing, height=1.0)
            from .stage import _colour, _paint

            if (color := _colour(colour_in(draw))) is not None:
                _paint(self.thing, color)
        else:  # nobody can draw it, so it is a round fellow in a bright colour
            index = sum(map(ord, self.name)) % 6
            ball = Circle(radius=0.5, stroke_width=0).set_fill(theme.ACCENTS[index], 1)
            self.thing = VGroup(ball, wrapped_text(self.name, theme.SMALL * 0.42, 1.3, color=theme.INK, font=theme.FONT, weight="BOLD").next_to(ball, DOWN, buff=0.05))  # so everybody knows who it is
            self.drawing = "ball"

    def stand(self, height: float) -> None:
        """Its full size, with the feet on its spot."""
        self.height = height
        if self.lively:
            self.thing.at_rest()
        self.thing.scale(height / max(self.thing.height, self.thing.width * 0.8, 1e-6)).move_to(self.spot, aligned_edge=DOWN)

    @property
    def lively(self) -> bool:
        return isinstance(self.thing, Character)

    def do(self, what: str, seconds: float = 1.5) -> None:
        if self.lively:
            self.thing.do(what, seconds)

    def look(self, feels: str, toward=None) -> VGroup | None:
        """The face for a feeling, in the right place, or None for somebody who has a face already."""
        if self.lively:
            self.feels = feels
            self.thing.feel(feels).face_to(0 if toward is None or feels == "deadpan" else np.sign(toward[0]))
        if _photo(self.thing) or _alive(self.drawing):
            return None
        head = self.thing[0] if self.drawing == "ball" else self.thing
        self.feels = feels
        return _face(feels, 0.5 * min(head.width, head.height), toward).move_to(head.get_center() + UP * 0.03 * head.height)


class _Shake(Animation):
    """The whole picture trembles, as if something heavy had hit the ground."""

    def __init__(self, view, strong: float = 0.16, **kwargs):
        self.strong = strong
        super().__init__(view, **kwargs)

    def begin(self) -> None:
        self.middle, self.close = self.mobject.centre.copy(), self.mobject.close
        super().begin()

    def interpolate_mobject(self, alpha: float) -> None:
        left = self.strong * (1 - alpha)
        self.mobject.centre = self.middle + left * np.array([np.sin(alpha * 40), np.cos(alpha * 53) * 0.7])
        self.mobject.close = self.close + 0.02 * (1 - alpha) if alpha < 1 else self.close


class _Way(Animation):
    """Somebody goes along a path of shifts: ``path(t)`` is how far it is from where it began."""

    def __init__(self, mob, path, turns: float = 0.0, **kwargs):
        self.path, self.turns, self.now, self.angle = path, turns, np.zeros(3), 0.0
        super().__init__(mob, rate_func=linear, **kwargs)

    def interpolate_mobject(self, alpha: float) -> None:
        there, angle = np.array(self.path(alpha), dtype=float), self.turns * alpha
        self.mobject.shift(there - self.now)
        if angle != self.angle:
            self.mobject.rotate(angle - self.angle, about_point=self.mobject.get_center())
        self.now, self.angle = there, angle


def _bubble(words: str, over: _Character, area) -> VGroup:
    """What somebody shouts, in a white bubble with its tip at the head."""
    text = wrapped_text(words, theme.SMALL * 1.05, min(3.6, area.width * 0.46), color=_DARK, font=theme.FONT, weight="BOLD")
    panel = RoundedRectangle(corner_radius=0.22, width=text.width + 0.55, height=text.height + 0.4, stroke_width=4, color=_DARK).set_fill(_PAPER, 1)
    head = over.thing.get_top()
    middle = np.array([np.clip(head[0] + 0.5 * np.sign(area.center[0] - head[0]), area.left + panel.width / 2, area.right - panel.width / 2), head[1] + 0.32 + panel.height / 2, 0])
    side = 0
    if middle[1] + panel.height / 2 > area.top + 0.1:  # no room above, so it goes to the side with more room
        middle[1] = area.top + 0.1 - panel.height / 2
        side = 1 if area.right - over.thing.get_right()[0] >= over.thing.get_left()[0] - area.left else -1
        middle[0] = np.clip(over.thing.get_center()[0] + side * (over.thing.width / 2 + panel.width / 2 + 0.1), area.left + panel.width / 2, area.right - panel.width / 2)
    panel.move_to(middle)
    text.move_to(middle).set_z_index(9)
    foot = np.array([np.clip(head[0], middle[0] - panel.width / 2 + 0.35, middle[0] + panel.width / 2 - 0.35), middle[1] - panel.height / 2 + 0.03, 0])
    tip = np.array([head[0], max(head[1] + 0.03, foot[1] - 0.35), 0])
    along = RIGHT
    if side:  # the bubble is beside the head, so its tip points to the side
        along, foot = UP, np.array([middle[0] - side * (panel.width / 2 - 0.03), middle[1], 0])
        tip = foot + np.array([-side * 0.3, -0.16, 0])
    tail = Polygon(foot - along * 0.14, foot + along * 0.14, tip, stroke_width=4, color=_DARK).set_fill(_PAPER, 1)
    hide = Line(foot - along * 0.12, foot + along * 0.12, stroke_width=7, color=_PAPER)
    made = VGroup(tail, panel, hide, text)
    for part in made[:3]:
        part.set_z_index(8)
    return made


def _bang(word: str, at) -> VGroup:
    """A comic star with a loud word in it."""
    words = Text(word, font_size=theme.SMALL * 1.35, color=_DARK, font=theme.FONT, weight="BOLD")
    a, b, n = words.width / 2 + 0.55, words.height / 2 + 0.55, 13
    corners = [np.array([np.cos(t) * a, np.sin(t) * b, 0]) * (1.0 if i % 2 else 1.42) for i, t in enumerate(np.linspace(0, 2 * PI, 2 * n, endpoint=False))]
    star = Polygon(*corners, stroke_width=6, color=ManimColor("#FF4D4D")).set_fill(ManimColor("#FFE04D"), 1).set_z_index(9)
    return VGroup(star, words.set_z_index(10)).rotate(0.12).move_to(at)


def story(cast, beats, place: str = "", party: bool = True) -> VGroup:
    """``cast``: (name, drawing, size) of 2 to 4 characters. ``beats``: one dict for each sentence with ``who``, ``does``, ``to``, ``with``, ``feels`` and ``shouts``.
    ``place`` is where it happens, such as "space" or "nature"."""
    area = building_area()
    theme.PLACE = place if place in theme.PLACES else "nature"
    people = [_Character(*c) for c in cast][:4]
    by_name = {c.name.lower(): c for c in people}
    wide, count = area.width > area.height * 1.05, len(people)
    floating = theme.PLACE in ("space", "sea", "body")
    ground = area.bottom + 0.12
    across = min(count, 4 if wide else 2)
    slot = area.width / across
    tall = min(area.height * (0.52 if wide else 0.3), slot * 0.78, 2.7)
    for i, c in enumerate(people):
        row, column = divmod(i, across)
        in_row = min(across, count - row * across)
        x = area.center[0] + (column - (in_row - 1) / 2) * slot * (1 if in_row == across else 0.9)
        up = row * area.height * 0.5 if not wide else 0.0
        if c.drawing in film._FLIES:  # the sun and a cloud do not stand on the ground
            up += (area.height * 0.42 if wide else area.height * 0.12) * (1 if c.size < 1 else 0.7)
        elif floating:
            up += area.height * (0.16 if i % 2 else 0.05)
        c.spot = np.array([x, ground + up, 0])
        c.stand(tall * c.size)
        c.spot[1] = min(c.spot[1], area.top - c.thing.height)
        c.thing.move_to(c.spot, aligned_edge=DOWN)
    frame = Rectangle(width=area.width, height=area.height, stroke_width=0, fill_opacity=0).move_to(area.center)
    picture = VGroup(frame)
    loose: list = []  # bubbles and signs that leave before the next beat

    def find(name) -> _Character | None:
        name = str(name or "").lower().strip()
        return by_name.get(name) or next((c for n, c in by_name.items() if name and (n in name or name in n)), None)

    def aim(*who, most=1.45, time=0.7) -> list:
        things = [c.group for c in who if c and c.here]
        return ascene[0].film.on(things, most, time, 0.66) if things and count > 1 else []

    ascene: list = [None]

    def enter(scene, c: _Character, feels: str) -> None:
        if c.here:
            return
        c.here, c.fallen = True, False
        c.stand(c.height)  # who was eaten became tiny, and comes back in the old size
        c.face = c.look(feels)
        c.group = VGroup(c.thing, *([c.face] if c.face else []))
        way = c.drawing in film._FLIES
        side = LEFT if c.spot[0] <= area.center[0] else RIGHT
        far = UP * (area.top - c.spot[1] + 1.5) if way else side * (abs(c.spot[0] - (area.left if side is LEFT else area.right)) + c.thing.width + 0.8)
        c.group.shift(far)
        scene.add(c.group)
        scene.hear("whoosh" if way else "boing")
        hops = 0 if way or c.lively else 3
        scene.play(_Way(c.group, lambda t: -far * ease_out_cubic(t) + UP * (0.45 * abs(np.sin(PI * hops * t)) * (1 - 0.4 * t)), run_time=1.3 if c.lively and not way else 1.0))
        if not c.lively:
            squash(scene, c)
        picture.add(c.group)

    def squash(scene, c: _Character, how: float = 0.14) -> None:
        """It lands softly: flat for a moment, and then as before."""
        if _photo(c.thing):
            return
        goal = c.group.copy()
        flat = c.group.copy().stretch(1 - how, 1).stretch(1 + how, 0).align_to(c.group, DOWN)
        scene.play(c.group.animate(run_time=0.12, rate_func=smooth).become(flat))
        scene.play(c.group.animate(run_time=0.3, rate_func=ease_out_back).become(goal))

    def turn_to(scene, c: _Character, feels: str, toward=None) -> None:
        """Another face at once, without a sign."""
        if c.here and not c.fallen and c.lively:
            c.look(feels, toward)
        elif c.here and not c.fallen and c.face is not None and (new := c.look(feels, toward)):
            c.group.remove(c.face).add(new)
            scene.remove(c.face)
            c.face = new
            scene.add(c.group)

    def all_eyes_on(scene, c: _Character) -> None:
        """The others look at whoever is on now."""
        for o in people:
            if o is not c:
                turn_to(scene, o, o.feels, c.thing.get_center() - o.thing.get_center())

    def startle(besides) -> list:
        """Everybody who stands around jumps when there is a bang."""
        return [_Way(o.group, lambda t: UP * 0.42 * np.sin(PI * min(1, t * 1.4)), run_time=0.45) for o in people if o.here and not o.fallen and o not in besides]

    def wind_up(scene, c: _Character, way=None) -> None:
        """Before a big move, one goes back a little and gets small. So people see that something is coming."""
        if _photo(c.thing):
            return
        back = np.zeros(3) if way is None or np.linalg.norm(way) < 1e-6 else -0.22 * way / np.linalg.norm(way)
        c.group.save_state()
        scene.play(c.group.animate(run_time=0.32, rate_func=smooth).stretch(0.82, 1).stretch(1.12, 0).align_to(c.group, DOWN).shift(back))
        scene.wait(0.16)
        scene.play(c.group.animate(run_time=0.1).restore())

    stared: list = []
    flown: list = []  # who flew away, and may fall down again at the end

    def come_back(scene) -> None:
        """Who flew away in the middle drops back in when it is all over."""
        c = next((c for c in flown if not c.here), None)
        if c is None:
            return
        c.face = c.look("surprised")
        c.group = VGroup(c.thing, *([c.face] if c.face else []))
        c.stand(c.height)
        c.face and c.face.move_to(c.thing.get_center())
        c.here = True
        way = UP * (area.top - c.spot[1] + c.thing.height + 0.6)
        c.group.shift(way)
        scene.add(c.group)
        scene.hear("slip")
        scene.play(_Way(c.group, lambda t: -way * t ** 2, turns=2 * PI, run_time=0.7))
        scene.hear("bonk")
        scene.play(*startle((c,)), _Shake(scene.view, 0.1, run_time=0.3))
        squash(scene, c, 0.3)

    def stare(scene, c: _Character | None) -> None:
        """Once in a video, after the loudest moment, somebody looks at us in silence."""
        if stared or c is None or not c.here or c.fallen:
            return
        stared.append(c)
        before = c.feels
        turn_to(scene, c, "deadpan")
        scene.play(*(scene.film.on([c.group], 1.75, 0.35, 0.75) or [c.group.animate(run_time=0.2).shift(ORIGIN)]))
        scene.hear("crickets")
        scene.wait(0.75)
        if c.face is not None:  # animals have their own eyes, and those cannot blink
            scene.play(c.face[0].animate(rate_func=there_and_back, run_time=0.22).stretch(0.08, 1))
        scene.wait(0.45)
        turn_to(scene, c, before)

    def feel(scene, c: _Character, feels: str) -> list:
        """The new face, and a small sign next to the head. Returns the animations."""
        moves = []
        if c.lively:
            c.look(feels)
        elif c.face is not None and (new := c.look(feels)):
            old, c.face = c.face, new
            c.group.remove(old).add(new)
            scene.remove(old)
            scene.add(c.group)
        if sign := _SIGN.get(feels):
            mark = icon(sign, height=max(0.42, 0.24 * c.thing.height)).set_z_index(7)
            side = RIGHT if c.thing.get_right()[0] + 0.5 < area.right else LEFT
            mark.move_to(c.thing.get_corner(UP + side) + side * 0.08 + DOWN * 0.1)
            loose.append(mark)
            moves.append(GrowFromCenter(mark, rate_func=ease_out_back))
        return moves

    def bang(scene, word: str, at, strong: float = 0.12, besides=()) -> None:
        star = _bang(word, np.array([np.clip(at[0], area.left + 1.3, area.right - 1.3), np.clip(at[1], area.bottom + 0.8, area.top - 0.7), 0]))
        scene.play(GrowFromCenter(star, rate_func=ease_out_back, run_time=0.4), _Shake(scene.view, strong, run_time=0.4), *startle(besides))
        scene.wait(0.35)
        scene.play(FadeOut(star, scale=1.3), run_time=0.2)

    def gone(scene, c: _Character) -> None:
        c.here = False
        picture.remove(c.group)
        scene.remove(c.group)

    def act(scene, c: _Character, does: str, other: _Character | None, thing: str, feels: str) -> None:
        g, toward = c.group, None
        if other is not None and other is not c:
            gap = other.thing.get_center() - c.thing.get_center()
            if min(c.spot[1], other.spot[1]) < ground + 0.3 and max(c.spot[1], other.spot[1]) < ground + 0.3:  # both stand on the ground, so nobody sinks into it
                gap[1] = 0
            toward = gap * max(0.0, 1 - (c.thing.width + other.thing.width) * 0.42 / max(np.linalg.norm(gap), 1e-6))
        if does in ("hits", "eats", "hugs", "chases") and toward is None:
            does = "shakes" if does == "hits" else "dances"
        if does == "crashes":
            aside = 0.0 if other is None or other is c else np.clip(other.spot[0] - c.spot[0], -1, 1) * max(0.0, abs(other.spot[0] - c.spot[0]) - (c.thing.width + other.thing.width) * 0.45)
            down, up = np.array([aside, ground - c.spot[1], 0]), np.array([-2.6 if c.spot[0] > area.center[0] else 2.6, area.height + 1.6, 0])
            if back := scene.film.whole(0.3):
                scene.play(*back)
            if c.fresh:
                c.fresh = False
                g.shift(up)
            else:
                scene.play(g.animate.shift(up), run_time=0.35)
            scene.hear("slip")
            scene.play(_Way(g, lambda t: -up * t ** 1.6 + down * t, turns=-2 * PI, run_time=0.9))
            scene.hear("boom")
            bang(scene, _BANG[does], c.thing.get_center() + UP * 0.7, 0.3, (c,))
            c.spot = c.spot + down
            stare(scene, other or next((o for o in people if o.here and o is not c), None))
        elif does == "hits":
            wind_up(scene, c, toward)
            scene.hear("whoosh")
            scene.play(_Way(g, lambda t: toward * ease_in_back(t), run_time=0.55))
            c.do("hits", 0.8)
            scene.wait(0.32) if c.lively else None
            scene.hear("bonk")
            meet = (c.thing.get_center() + other.thing.get_center()) / 2
            bang(scene, thing if thing and len(thing) < 9 and thing.isupper() else _BANG[does], meet + UP * 0.5, 0.12, (c, other))
            scene.play(_Way(g, lambda t: -toward * smooth(t), run_time=0.6), other.group.animate(rate_func=wiggle, run_time=0.8).rotate(0.18).shift(RIGHT * 0.12))
            stare(scene, other)
        elif does == "eats":
            wind_up(scene, c, toward)
            scene.hear("whoosh")
            scene.play(_Way(g, lambda t: toward * smooth(t), run_time=0.7))
            c.do("eats", 1.2)
            scene.hear("crunch")
            other.group.generate_target()
            other.group.target.scale(0.05).move_to(c.thing.get_center())
            from manim import MoveToTarget

            scene.play(MoveToTarget(other.group), run_time=0.35)
            gone(scene, other)
            bang(scene, _BANG[does], c.thing.get_center() + UP * 0.6, 0.06, (c,))
            scene.play(_Way(g, lambda t: -toward * smooth(t), run_time=0.6))
            squash(scene, c, -0.12)
        elif does == "hugs":
            scene.play(_Way(g, lambda t: toward * smooth(t), run_time=0.8))
            c.do("hugs", 1.6)
            other.do("cheers", 1.2)
            heart = icon("red-heart", height=0.8).move_to((c.thing.get_top() + other.thing.get_top()) / 2 + UP * 0.35).set_z_index(7)
            heart.set_y(min(heart.get_y(), area.top - 0.4))
            scene.hear("chime")
            scene.play(GrowFromCenter(heart, rate_func=ease_out_back), VGroup(c.group, other.group).animate(rate_func=there_and_back).scale(1.06), run_time=0.8)
            scene.play(FadeOut(heart, shift=UP * 0.4), _Way(g, lambda t: -toward * smooth(t)), run_time=0.7)
        elif does == "chases":
            reach = np.array([area.width * 0.22 * (1 if other.spot[0] >= c.spot[0] else -1), 0, 0])
            run = lambda way, lively: (lambda t: way * np.sin(2 * PI * t) + UP * 0.22 * abs(np.sin(6 * PI * t)) * (not lively))  # noqa: E731
            scene.hear("steps")
            limit = lambda x: reach * min(1, max(0.25, (area.width / 2 - abs(x.spot[0] - area.center[0]) + 0.4) / (area.width * 0.22)))  # noqa: E731
            scene.play(_Way(other.group, run(limit(other), other.lively), run_time=2.2), _Way(g, run(limit(c) * 0.9, c.lively), run_time=2.2))
        elif does == "throws":
            goal = other.thing.get_center() if other else np.array([area.right if c.spot[0] < area.center[0] else area.left, c.thing.get_center()[1], 0])
            start = c.thing.get_center()
            small = {"dust": "cloud", "smoke": "cloud", "ash": "cloud", "acid": "droplet"}.get(thing.lower()) or drawing_for(thing) if thing else None
            for i in range(3):
                ball = (icon(small, height=0.6) if small else VGroup(Circle(radius=0.2, stroke_width=0).set_fill(theme.ACCENTS[1], 1))).move_to(start).set_z_index(6)
                if c.lively:
                    c.do("throws", 0.7)
                    scene.wait(0.3)
                scene.add(ball)
                scene.hear("whoosh")
                scene.play(_Way(ball, lambda t: (goal - start) * t + UP * 1.5 * np.sin(PI * t), turns=-3 * PI, run_time=0.6 if i else 0.8))
                scene.hear("pop")
                scene.play(FadeOut(ball, scale=1.8), *([other.group.animate(rate_func=there_and_back).scale(1.08)] if other else []), run_time=0.18)
        elif does in ("grows", "shrinks"):
            factor = 1.45 if does == "grows" else 0.5
            factor = min(factor, (area.top - c.spot[1]) / max(c.thing.height, 1e-6), slot * 1.25 / max(c.thing.width, 1e-6)) if does == "grows" else factor
            wind_up(scene, c)
            scene.hear("rise" if does == "grows" else "slip")
            scene.play(g.animate(rate_func=ease_out_back).scale(max(factor, 0.3), about_point=g.get_bottom()), run_time=1.0)
        elif does in ("rises", "sinks"):
            low, high = ground - 0.05, area.top - c.thing.height - 0.55
            way = UP * ((high if does == "rises" else low) - c.thing.get_bottom()[1])
            if abs(way[1]) < 0.4:  # it is there already, so it comes from the other side
                g.shift(way * 0 + (DOWN if does == "rises" else UP) * (high - low))
                way = (UP if does == "rises" else DOWN) * (high - low)
            scene.hear("rise" if does == "rises" else "slip")
            scene.play(_Way(g, lambda t: way * smooth(t) + RIGHT * 0.18 * np.sin(4 * PI * t) * (1 - t), run_time=1.6), *scene.film.whole(1.0))
            c.spot = np.array([c.spot[0], c.thing.get_bottom()[1], 0])
        elif does == "explodes":
            scene.hear("rattle")
            scene.play(g.animate(rate_func=there_and_back).scale(1.15), run_time=0.35)
            scene.wait(0.55)  # the silence before the bang is half of the joke
            scene.play(g.animate(rate_func=ease_in_cubic).scale(1.35), run_time=0.25)
            middle = c.thing.get_center()
            pieces = VGroup(*(Circle(radius=0.07 + 0.09 * (i % 3), stroke_width=0).set_fill(theme.ACCENTS[(1, 3, 5)[i % 3]], 1).move_to(middle) for i in range(16)))
            gone(scene, c)
            scene.add(pieces)
            scene.hear("boom")
            star = _bang(_BANG[does], np.array([np.clip(middle[0], area.left + 1.3, area.right - 1.3), np.clip(middle[1], area.bottom + 0.8, area.top - 0.7), 0]))
            scene.play(GrowFromCenter(star, rate_func=ease_out_back), _Shake(scene.view, 0.3), *startle((c,)), *(p.animate.shift(2.3 * np.array([np.cos(i * 2.4), np.sin(i * 2.4), 0]) * (0.6 + 0.15 * (i % 4))).set_opacity(0) for i, p in enumerate(pieces)), run_time=0.8)
            scene.remove(pieces)
            scene.wait(0.3)
            scene.play(FadeOut(star, scale=1.3), run_time=0.25)
            stare(scene, next((o for o in people if o.here and o is not c), None))
        elif does == "becomes":
            old, middle = g, c.thing.get_center()
            c.put_on(thing or c.name)
            c.stand(c.height)
            c.face = c.look(feels)
            c.group = VGroup(c.thing, *([c.face] if c.face else []))
            puff = VGroup(*(Circle(radius=0.38, stroke_width=0).set_fill(_PAPER, 0.95).move_to(middle + 0.5 * np.array([np.cos(a), np.sin(a), 0]) * c.height * 0.6) for a in np.linspace(0, 2 * PI, 8, endpoint=False)))
            puff.set_z_index(6)
            scene.hear("become")
            scene.play(GrowFromPoint(puff, middle), run_time=0.3)
            picture.remove(old)
            scene.remove(old)
            scene.add(c.group, puff)
            picture.add(c.group)
            scene.play(*(p.animate.shift((p.get_center() - middle) * 0.9).set_opacity(0) for p in puff), run_time=0.6)
            scene.remove(puff)
            squash(scene, c)
        elif does == "multiplies":
            around = [np.array([dx, dy, 0]) for dx, dy in ((-0.75, 0.15), (0.75, 0.15), (-0.4, 0.8), (0.4, 0.8), (0, 1.25))]
            for i, d in enumerate(around):
                twin = g.copy().scale(0.45).move_to(g.get_center() + d * c.thing.width * 0.9)
                twin.set_x(np.clip(twin.get_x(), area.left + twin.width / 2, area.right - twin.width / 2)).set_y(min(twin.get_y(), area.top - twin.height / 2)).set_z_index(3)
                loose.append(twin)
                scene.hear("pop", 0.16 * i)
            scene.play(LaggedStart(*(GrowFromPoint(t, g.get_center(), rate_func=ease_out_back) for t in loose[-5:]), lag_ratio=0.3, run_time=1.3))
        elif does == "faints":
            scene.hear("slip")
            near = min((o for o in people if o.here and o is not c), key=lambda o: abs(o.group.get_x() - g.get_x()), default=None)
            way = (1 if near.group.get_x() > g.get_x() else -1) if near is not None and abs(near.group.get_x() - g.get_x()) < 2.5 * c.thing.width else -1 if c.spot[0] <= area.center[0] else 1  # away from who stands next to it
            c.tilt = way
            c.do("faints", 0.6)
            c.turned = way * (PI if c.lively and c.thing.kind != "person" else PI / 2)  # an animal rolls onto its back
            scene.play(Rotate(g, c.turned, about_point=g.get_bottom() + way * LEFT * 0.2 if abs(c.turned) < 2 else g.get_center(), rate_func=ease_out_bounce), run_time=0.9)
            scene.play(g.animate.move_to([g.get_x(), c.spot[1], 0], aligned_edge=DOWN), run_time=0.15)
            c.fallen = True
        elif does == "flies away":
            wind_up(scene, c)
            flown.append(c)
            scene.hear("whoosh")
            side = 1 if c.spot[0] >= area.center[0] else -1
            scene.play(_Way(g, lambda t: np.array([side * area.width * 0.7, area.height * 0.8, 0]) * ease_in_cubic(t), turns=-side * 2 * PI, run_time=1.2))
            gone(scene, c)
        elif does == "sleeps" and c.lively:
            c.do("sleeps", 1.0)
            scene.wait(1.6)
        elif does == "shakes" and c.lively:
            scene.hear("rattle")
            c.do("shakes", 1.4)
            scene.wait(1.2)
        elif does == "dances" and c.lively:
            scene.hear("stream")
            c.do("dances", 2.0)
            scene.wait(1.9)
        elif c.lively and does not in ("sleeps", "shakes", "dances"):  # it talks, with the whole body
            if way := _SAYS.get(feels):
                c.do(way, 1.2)
                scene.wait(0.9)
            else:
                c.do("talks", 1.6)
        elif does == "sleeps":
            scene.play(g.animate(rate_func=there_and_back).scale(1.05, about_point=g.get_bottom()), run_time=1.4)
        elif does == "shakes":
            scene.hear("rattle")
            scene.play(_Way(g, lambda t: RIGHT * 0.09 * np.sin(18 * PI * t) * (1 - t), run_time=1.0))
        elif does == "dances":
            scene.hear("stream")
            scene.play(_Way(g, lambda t: RIGHT * 0.35 * np.sin(4 * PI * t) + UP * 0.3 * abs(np.sin(4 * PI * t)), run_time=1.6))
        else:  # it talks
            scene.play(_Way(g, lambda t: UP * 0.16 * abs(np.sin(2 * PI * t)), run_time=0.6))

    def go(scene, n: int) -> None:
        ascene[0] = scene
        beat = beats[min(n, len(beats) - 1)]
        if loose:
            scene.play(*(FadeOut(x, scale=0.7) for x in loose), run_time=0.2)
            loose.clear()
        c, other, feels, does = find(beat.get("who")) or people[0], find(beat.get("to")), str(beat.get("feels") or "calm"), str(beat.get("does") or "talks")
        if c.fallen:  # up again
            scene.play(Rotate(c.group, -c.turned), run_time=0.3)
            c.do("looks", 1.0)
            c.stand(c.height)
            c.group.move_to(c.spot, aligned_edge=DOWN)
            c.fallen = False
        if n == 0 and c is not people[0] and does != "comes" and not any(b.get("who") == people[0].name and b.get("does") in ("comes", "crashes") for b in beats):  # the main character is there from the beginning, so something can happen to somebody
            enter(scene, people[0], "calm")
        if does == "crashes" and not c.here:  # it comes from the sky, and not on foot
            c.here = True
            c.face = c.look(feels)
            c.group, c.fresh = VGroup(c.thing, *([c.face] if c.face else [])), True
            picture.add(c.group)
        enter(scene, c, feels if does != "becomes" else "calm")
        if other is not None and other is not c:
            enter(scene, other, {"hits": "scared", "eats": "scared", "chases": "scared", "hugs": "happy"}.get(does, "surprised"))
        if does != "crashes" and (shot := aim(c, other if does in ("hits", "eats", "hugs", "throws", "chases") else None)):
            scene.play(*shot)
        if does not in ("explodes", "becomes", "flies away", "crashes") and (moves := feel(scene, c, feels)):
            scene.play(*moves, run_time=0.35)
            scene.hear("gasp" if feels in ("scared", "surprised") else None)
        if does in ("grows", "shrinks", "faints", "multiplies", "becomes", "dances", "chases", "throws", "hits", "eats", "hugs", "rises", "sinks") and loose:
            scene.play(*(FadeOut(x) for x in loose), run_time=0.15)
            loose.clear()
        all_eyes_on(scene, c)
        if other is not None and other is not c and does not in ("explodes", "becomes"):
            turn_to(scene, c, feels, other.thing.get_center() - c.thing.get_center())
        words = str(beat.get("shouts") or "").strip()
        before = does in ("explodes", "flies away", "eats", "hits", "chases")  # first the shout, then the bang
        if words and before:
            shout(scene, c, words)
            scene.wait(max(0.9, 0.28 * len(words.split())))
            scene.play(*(FadeOut(x) for x in loose), run_time=0.15)
            loose.clear()
        act(scene, c, does, other, str(beat.get("with") or "").strip(), feels)
        if words and not before and c.here:
            shout(scene, c, words)
        if other is not None and other.here and does in ("hits", "throws") and other.face is not None:
            feel(scene, other, "sad" if does == "hits" else "surprised")
            loose.pop().set_opacity(0) if loose and not words else None
        if n >= len(beats) - 1:
            if back := scene.film.whole(0.8):
                scene.play(*back)
            sad = feels in ("sad", "scared") or does == "faints"
            if sad:
                scene.hear("wah")
            elif party:
                come_back(scene)
            if party and feels not in ("sad", "scared", "angry") and does != "faints":  # nobody claps when somebody is unhappy
                confetti(scene)

    def shout(scene, c: _Character, words: str) -> None:
        made = _bubble(words, c, area)
        loose.append(made)
        c.do("talks", max(1.2, 0.36 * len(words.split())))
        scene.hear("pop")
        if not scene.film.sees([made, c.group]):
            scene.play(*(scene.film.on([made, c.group], 1.35, 0.5, 0.95) or scene.film.whole(0.5)))
        scene.play(GrowFromPoint(made, c.thing.get_top(), rate_func=ease_out_back), run_time=0.4)

    def confetti(scene) -> None:
        rng = np.random.default_rng(7)
        bits = VGroup(*(Rectangle(width=0.13, height=0.22, stroke_width=0).set_fill(theme.ACCENTS[i % 6], 1).move_to([rng.uniform(area.left, area.right), area.top + rng.uniform(0.2, 1.2), 0]).rotate(rng.uniform(0, PI)).set_z_index(5) for i in range(44)))
        scene.hear("tada")
        for c in people:
            if c.here and not c.fallen:
                c.do("cheers", 2.4)
        scene.add(bits)
        scene.play(*(_Way(b, (lambda s, w: lambda t: np.array([s * np.sin(5 * t + w), -w * t, 0]))(rng.uniform(-0.4, 0.4), rng.uniform(3.0, area.height + 1.0)), turns=rng.uniform(-9, 9)) for b in bits), run_time=2.2)
        scene.play(FadeOut(bits), run_time=0.3)

    def alive(seconds: float) -> list:
        """While people read, everybody breathes a little."""
        return [film.Alive(c.group, "sway" if i % 2 else "breathe", seconds) for i, c in enumerate(people) if c.here and not c.fallen and not c.lively and not _photo(c.thing)]

    picture.claw_go, picture.claw_alive = go, alive
    picture.claw_enter = lambda: FadeIn(frame, run_time=0.05)
    picture.claw_story = True
    return picture
