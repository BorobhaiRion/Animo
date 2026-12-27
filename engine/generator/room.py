"""Several models that take turns. On most PCs only one of them fits into the memory at a time."""

from __future__ import annotations

import time
from collections.abc import Callable

from .llm import LocalModel
from .models import ModelError, memory_gb


_WORKING = int(1.6 * 2**30)  # what a model needs besides its file, measured with 4B and 9B models
_SPARE = int(1.2 * 2**30)  # for Windows and everything else that is open


class Room:
    def __init__(self, space: float | None = None):
        # Models need more than their file size, and Windows, the browser and Manim need their share. With 16 GB
        # the models take turns, with 32 GB they stay side by side.
        self.space = space or memory_gb() * 2**30 * 0.4
        self._inside: dict[tuple, LocalModel] = {}  # the one used last is at the end

    def enter(self, model_id: str, eyes: bool = False, instructions: list[dict] | None = None, on_load: Callable[[bool], None] = lambda begins: None,
              careful: bool = False) -> LocalModel:
        """The model, ready to talk. Others leave if there is not enough space for all.

        ``instructions`` only matter when it has to be loaded: then it remembers them from last time. ``on_load`` is called
        with True before a model is loaded, and with False when it is ready. ``careful`` is for a model that is nice to have:
        it only comes if the PC keeps some memory for everything else, and otherwise raises ModelError.
        """
        key = (model_id, eyes)
        model = self._inside.pop(key, None)
        if model and model.process and model.process.poll() is None:
            self._inside[key] = model
            model.use(instructions)
            return model
        new = LocalModel(model_id, eyes=eyes, instructions=instructions)
        while self._inside and sum(map(_size, self._inside.values())) + _size(new) > self.space:
            self.leave(next(iter(self._inside)))
        on_load(True)
        try:
            if careful:
                _wait_for_memory(_size(new) + _WORKING + _SPARE, tries=10, least=1.0)
            else:
                _wait_for_memory(_size(new))
            self._inside[key] = new.__enter__()
        finally:
            on_load(False)
        return new

    def leave(self, key: tuple) -> None:
        self._inside.pop(key).__exit__()

    def empty(self) -> None:
        for key in list(self._inside):
            self.leave(key)


def _wait_for_memory(needed: int, pause: Callable[[float], None] = time.sleep, tries: int = 40, least: float = 0.8) -> None:
    """A model that just left needs a moment to give its memory back. Without enough of it the whole PC would stand still."""
    for _ in range(tries):
        if memory_gb(free=True) * 2**30 > needed:
            return
        pause(0.5)
    if memory_gb(free=True) * 2**30 < least * needed:
        raise ModelError(f"The AI needs about {needed / 1e9:.0f} GB of free memory, and this PC has less right now. Close other programs, such as browser tabs, and try again.")


def _size(model: LocalModel) -> int:
    return model.info["size"] + (model.info["eyes"]["size"] if model.eyes else 0)
