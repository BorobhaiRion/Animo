"""Video ratios. Kept outside clawkit so the app can check them without loading Manim."""

SHAPES = ("16:9", "9:16", "1:1", "4:5", "4:3", "21:9")  # offered in the app; other ratios work too
WIDEST = 2.4


def parse_shape(shape: str) -> tuple[float, float]:
    """"16:9" becomes (16, 9). Accepts any ratio between 1:2.4 and 2.4:1."""
    try:
        w, h = (float(part) for part in str(shape).replace("x", ":").split(":"))
        if not 1 / WIDEST <= w / h <= WIDEST:
            raise ValueError
    except (ValueError, ZeroDivisionError):
        raise ValueError(f"{str(shape)!r} is not a usable video ratio. Try 16:9, 9:16 or 1:1.") from None
    return w, h


def check_shape(shape: str) -> str:
    """The ratio in its normal form, or an error that explains what is allowed."""
    w, h = parse_shape(shape)
    return f"{w:g}:{h:g}"
