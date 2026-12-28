"""Pictures the user added, drawn as ordinary shapes.

Manim keeps images apart from everything else: they cannot join a VGroup, turn or change shape with it.
Here a picture is the filling of a normal shape, so it works everywhere a circle or a square does.
"""

from __future__ import annotations

from pathlib import Path

import cairo
import numpy as np
from manim import Camera, Circle, ManimColor, Mobject, Rectangle, VMobject
from PIL import Image

LARGEST = 2048  # pixels on the longer side
_files: dict[str, Path] = {}


class _Filling:
    """The pixels of a picture, and where they belong on the untouched shape."""

    def __init__(self, image: Image.Image, shape: VMobject):
        pixels = np.asarray(image.convert("RGBA"), dtype=np.uint16)
        alpha = pixels[:, :, 3:]
        self._pixels = np.concatenate([pixels[:, :, :3] * alpha // 255, alpha], axis=2).astype(np.uint8).copy()
        # Manim keeps red first, so the bytes go in as they are.
        self.surface = cairo.ImageSurface.create_for_data(self._pixels, cairo.FORMAT_ARGB32, image.width, image.height)
        self.size = image.size
        seen = alpha > 0
        self.average = ManimColor.from_rgb((pixels[:, :, :3] * seen).sum(axis=(0, 1)) / max(1, seen.sum()) / 255)
        self.points = shape.points[:, :2].copy()

    def __deepcopy__(self, _memo):
        return self  # copies of a shape share the pixels

    def _to_pixels(self, points: np.ndarray) -> np.ndarray:
        low, high = self.points.min(axis=0), self.points.max(axis=0)
        x = (points[:, 0] - low[0]) / (high[0] - low[0]) * self.size[0]
        y = (high[1] - points[:, 1]) / (high[1] - low[1]) * self.size[1]
        return np.column_stack([x, y])

    def matrix(self, now: np.ndarray) -> cairo.Matrix | None:
        """From places in the scene to pixels, after any moving, scaling, turning or mirroring."""
        if len(now) == len(self.points):
            here, pixels = now, self._to_pixels(self.points)
        else:  # the outline is changing into another shape, so use the frame around it
            (x0, y0), (x1, y1) = now.min(axis=0), now.max(axis=0)
            here = np.array([[x0, y1], [x1, y1], [x0, y0]])
            pixels = np.array([[0, 0], [self.size[0], 0], [0, self.size[1]]], dtype=float)
        if np.ptp(here, axis=0).min() < 1e-6:
            return None
        (xx, yx), (xy, yy), (x, y) = np.linalg.lstsq(np.column_stack([here, np.ones(len(here))]), pixels, rcond=None)[0]
        return cairo.Matrix(xx, yx, xy, yy, x, y)


def _fill(camera: Camera, ctx: cairo.Context, shape: VMobject):
    filling = getattr(shape, "claw_filling", None)
    if filling is None:
        return _plain_fill(camera, ctx, shape)
    matrix, opacity = filling.matrix(camera.transform_points_pre_display(shape, shape.points)[:, :2]), float(shape.get_fill_opacity())
    if matrix is not None and opacity > 0:
        pattern = cairo.SurfacePattern(filling.surface)
        pattern.set_filter(cairo.FILTER_BEST)
        pattern.set_matrix(matrix)
        ctx.save()
        ctx.clip_preserve()
        ctx.set_source(pattern)
        ctx.paint_with_alpha(min(opacity, 1))
        ctx.restore()
    return camera


_plain_fill = Camera.apply_fill


def install() -> None:
    Camera.apply_fill = _fill


def use(files: dict[str, str]) -> None:
    """The pictures of this project, by name. Scenes only know the names, never the files."""
    _files.clear()
    _files.update({name.lower(): Path(file) for name, file in files.items()})


def exists(name) -> bool:
    return str(name).strip().lower() in _files


def _load(name) -> Image.Image:
    if not exists(name):
        known = ", ".join(f'"{n}"' for n in _files)
        raise ValueError(f'There is no picture named "{name}". ' + (f"The user only added: {known}. " if known else "")
                         + f'Draw it yourself, for example with ball("{name}") or shapes.')
    with Image.open(_files[str(name).strip().lower()], formats=("PNG",)) as image:
        image.thumbnail((LARGEST, LARGEST))
        return image.convert("RGBA")


def _fill_with(shape: VMobject, image: Image.Image) -> VMobject:
    shape.claw_filling = _Filling(image, shape)
    return shape.set_fill(shape.claw_filling.average, 1)


def picture(name, height: float = 3.0) -> VMobject:
    """A picture the user added, with its own proportions."""
    image = _load(name)
    frame = Rectangle(width=height * image.width / image.height, height=height, stroke_width=0)
    return _fill_with(frame, image)


def round_picture(name, radius: float) -> VMobject:
    """The middle of a picture as a circle, for a head."""
    image = _load(name)
    side = min(image.size)
    left, top = (image.width - side) // 2, (image.height - side) // 2
    return _fill_with(Circle(radius=radius), image.crop((left, top, left + side, top + side)))


def has_picture(mob: Mobject) -> bool:
    return any(hasattr(m, "claw_filling") or hasattr(m, "claw_icon") for m in mob.get_family())
