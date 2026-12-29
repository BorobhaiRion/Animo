"""What the pictures of this scene know about themselves, for the check of captions and formulas."""

things: list = []
speech: list[dict] = []  # sound files for the captions, in order. Set by the worker
sounds = False  # with sound effects. Set by the worker
pace = 1.0  # how much longer everything takes. The scene says it itself, so it stays the same if the video is made again
labels = True  # names below the drawings
presenter = False  # one person is on screen, so the next picture gets the half next to them


def remember(thing):
    if not any(t is thing for t in things):  # checks such as "there is only one atom" count these
        things.append(thing)
    return thing


def forget() -> None:
    things.clear()
