"""What the pictures of this scene know about themselves, for the check of captions and formulas."""

things: list = []
speech: list[dict] = []  # sound files for the captions, in order. Set by the worker
sounds = False  # with sound effects. Set by the worker
pace = 1.0  # how much longer everything takes. The scene says it itself, so it stays the same if the video is made again
labels = True  # names below the drawings
presenter = False  # one person is on screen, so the next picture gets the half next to them


world: dict | None = None  # the film of a 3D world and the place of each thing in it. Set by the worker
in_world = False  # this scene has a 3D world behind it
world_name = ""
world_moments: list[tuple[float, str]] = []  # when it has to look how


def remember(thing):
    if not any(t is thing for t in things):  # checks such as "there is only one atom" count these
        things.append(thing)
    return thing


def forget() -> None:
    global in_world, world_name
    things.clear()
    world_moments.clear()
    in_world, world_name = False, ""
