"""What the pictures of this scene know about themselves, for the check of captions and formulas."""

things: list = []


def remember(thing):
    things.append(thing)
    return thing


def forget() -> None:
    things.clear()
