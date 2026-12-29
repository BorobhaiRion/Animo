"""Sound effects, worked out with a few formulas. Nothing is recorded or downloaded, so there is no licence to think of and nothing to install.

Every sound is short and quiet. A drawing brings its own one along, such as rain, an engine or a heartbeat, and what happens on the stage has a small sign.
"""

from __future__ import annotations

import wave
from pathlib import Path

import numpy as np

RATE = 44100
_rng = np.random.default_rng(3)
NOTES = [523.25, 587.33, 659.25, 783.99, 880.0, 1046.5]  # they fit together in any order


def _time(seconds: float) -> np.ndarray:
    return np.arange(int(RATE * seconds)) / RATE


def _soft(x: np.ndarray, rise: float = 0.01, fall: float = 0.08) -> np.ndarray:
    """No click at the beginning and the end."""
    a, b = max(1, int(RATE * rise)), max(1, int(RATE * fall))
    x = x.copy()
    x[:a] *= np.linspace(0, 1, a)
    x[-b:] *= np.linspace(1, 0, b)
    return x


def _noise(seconds: float, low: float, high: float) -> np.ndarray:
    """Noise between two pitches, such as wind (low) or rain (high)."""
    n = int(RATE * seconds)
    spectrum, pitch = np.fft.rfft(_rng.standard_normal(n)), np.fft.rfftfreq(n, 1 / RATE)
    x = np.fft.irfft(spectrum * np.exp(-0.5 * ((np.log(np.maximum(pitch, 1)) - np.log((low * high) ** 0.5)) / (np.log(high / low) / 2)) ** 2), n)
    return x / max(np.abs(x).max(), 1e-9)


def _ring(pitch: float, seconds: float, fade: float, parts=((1, 1.0), (2, 0.35), (3, 0.12))) -> np.ndarray:
    t = _time(seconds)
    return sum(k * np.sin(2 * np.pi * pitch * m * t) * np.exp(-t * fade * m ** 0.7) for m, k in parts)


def _glide(start: float, end: float, seconds: float) -> np.ndarray:
    t = _time(seconds)
    return np.sin(2 * np.pi * np.cumsum(start * (end / start) ** (t / seconds)) / RATE)


def _at(seconds: float, *pieces) -> np.ndarray:
    """Several short sounds at their moments."""
    x = np.zeros(int(RATE * seconds))
    for when, piece in pieces:
        i = int(RATE * when)
        piece = piece[:max(0, len(x) - i)]
        x[i:i + len(piece)] += piece
    return x


def _swell(x: np.ndarray, beats: float, depth: float = 0.6) -> np.ndarray:
    return x * (1 - depth + depth * np.sin(np.pi * beats * np.linspace(0, 1, len(x))) ** 2)


def _chirp() -> np.ndarray:
    return _at(1.6, *((w, _soft(_glide(a, b, 0.09), 0.01, 0.03) * 0.7) for w, a, b in ((0, 3200, 4300), (0.13, 4200, 3300), (0.28, 3300, 4500), (0.8, 3100, 4200), (0.94, 4300, 3400))))


def _drops(count: int, seconds: float) -> np.ndarray:
    return _at(seconds, *((w, _soft(_glide(p, p * 2.1, 0.07), 0.004, 0.05) * 0.8) for w, p in zip(np.linspace(0, seconds - 0.2, count) + _rng.uniform(0, 0.08, count), _rng.uniform(500, 900, count))))


SOUNDS = {  # what happens on the stage
    "pop": lambda: _soft(_glide(340, 760, 0.09), 0.004, 0.05),
    "leave": lambda: _soft(_glide(620, 260, 0.16), 0.01, 0.1),
    "whoosh": lambda: _soft(_noise(0.7, 260, 1700), 0.3, 0.38),
    "near": lambda: _soft(_noise(1.0, 110, 520), 0.5, 0.48) * 0.8,
    "hop": lambda: _soft(_glide(260, 520, 0.12), 0.005, 0.07),
    "tick": lambda: _soft(_ring(1500, 0.06, 70), 0.001, 0.03),
    "swish": lambda: _soft(_noise(0.45, 900, 4200), 0.15, 0.28) * 0.7,
    "become": lambda: _at(1.3, (0, _soft(_glide(420, 1500, 0.5) * np.linspace(0.1, 0.5, int(RATE * 0.5)), 0.05, 0.05)), *((0.5 + i * 0.06, _soft(_ring(p, 0.6, 8), 0.004, 0.2) * 0.5) for i, p in enumerate((1046.5, 1318.5, 1568.0)))),
    "chime": lambda: _soft(_ring(1046.5, 1.1, 5) + 0.6 * _ring(1568, 1.1, 6), 0.004, 0.3),
    "rattle": lambda: _at(0.9, *((i * 0.07, _soft(_noise(0.05, 300, 1500), 0.004, 0.03)) for i in range(11))),
    "stream": lambda: _at(2.2, *((i * 0.36, _soft(_ring(NOTES[i % 5], 0.35, 14), 0.004, 0.15) * 0.6) for i in range(6))),
    **{f"note{i}": (lambda p=p: _soft(_ring(p, 0.9, 6), 0.005, 0.3)) for i, p in enumerate(NOTES)},
    # what happens in a cartoon
    "boing": lambda: _soft(np.sin(2 * np.pi * np.cumsum(230 + 190 * np.exp(-_time(0.55) * 5) * np.sin(2 * np.pi * 13 * _time(0.55)) + 160 * _time(0.55)) / RATE) * np.exp(-_time(0.55) * 5), 0.004, 0.15),
    "bonk": lambda: _soft(_glide(420, 150, 0.22) * np.exp(-_time(0.22) * 14) + 0.5 * _noise(0.22, 300, 1500) * np.exp(-_time(0.22) * 40), 0.001, 0.06),
    "boom": lambda: _soft(_noise(1.5, 35, 420) * np.exp(-_time(1.5) * 3) + 0.8 * _glide(120, 32, 1.5) * np.exp(-_time(1.5) * 3.5), 0.002, 0.5),
    "crunch": lambda: _at(0.55, *((w, _soft(_noise(0.07, 700, 4200), 0.001, 0.04) * a) for w, a in ((0, 1), (0.05, 0.6), (0.18, 0.9), (0.24, 0.5), (0.36, 0.7)))),
    "rise": lambda: _soft(_glide(280, 1100, 0.85) * np.linspace(0.5, 1, int(RATE * 0.85)), 0.03, 0.12),
    "slip": lambda: _soft(_glide(1150, 240, 0.8), 0.02, 0.15),
    "gasp": lambda: _soft(_noise(0.35, 900, 3800) * np.linspace(0.1, 1, int(RATE * 0.35)), 0.08, 0.06),
    "crickets": lambda: _at(1.7, *((w + k * 0.045, _soft(np.sin(2 * np.pi * 4300 * _time(0.03)), 0.005, 0.012) * 0.6) for w in (0.1, 0.55, 1.2) for k in range(4))),
    "wah": lambda: _at(2.3, *((w, _soft(sum(np.sin(2 * np.pi * np.cumsum(p * (1 - bend * np.linspace(0, 1, int(RATE * n)) ** 2) + 5 * np.sin(2 * np.pi * 6 * _time(n))) / RATE * m) / m ** 1.4 for m in range(1, 7)), 0.03, 0.08) * 0.5) for w, p, n, bend in ((0, 311, 0.36, 0.02), (0.42, 294, 0.36, 0.02), (0.84, 277, 0.36, 0.02), (1.26, 262, 1.0, 0.1)))),
    "tada": lambda: _at(2.0, *((0, _soft(_ring(p, 0.22, 6), 0.004, 0.06) * 0.6) for p in (523.25, 659.25, 783.99)), *((0.2, _soft(_ring(p, 1.7, 2.4), 0.004, 0.6) * 0.8) for p in (523.25, 659.25, 783.99, 1046.5))),
    # what a drawing brings along
    "rain": lambda: _soft(_noise(3.4, 2200, 8000) * 0.7 + _drops(16, 3.4) * 0.12, 0.6, 1.1),
    "wind": lambda: _soft(_swell(_noise(3.4, 160, 750), 2.2), 0.8, 1.2),
    "waves": lambda: _soft(_swell(_noise(3.8, 240, 2400), 2, 0.85), 0.6, 1.1),
    "fire": lambda: _soft(_noise(3.0, 90, 420) * 0.4 + _at(3.0, *((w, _soft(_noise(0.02, 1200, 5000), 0.001, 0.01) * a) for w, a in zip(_rng.uniform(0, 2.9, 38), _rng.uniform(0.3, 1, 38)))), 0.4, 0.8),
    "birds": _chirp,
    "bee": lambda: _soft(_swell(sum(np.sin(2 * np.pi * 190 * m * _time(1.8) + 2 * np.sin(2 * np.pi * 5 * _time(1.8))) / m for m in range(1, 7)), 1, 0.7) * 0.4, 0.4, 0.6),
    "heart": lambda: _at(2.6, *((w + d, _soft(_glide(p, p * 0.6, 0.13), 0.01, 0.07) * a) for w in (0, 0.85, 1.7) for d, p, a in ((0, 82, 1), (0.23, 66, 0.75)))),
    "clock": lambda: _at(3.0, *((i * 0.5, _soft(_ring(2100 if i % 2 else 1650, 0.05, 90), 0.001, 0.03)) for i in range(6))),
    "engine": lambda: _soft(sum(np.sin(2 * np.pi * np.cumsum(np.linspace(46, 74, int(RATE * 1.7))) / RATE * m) / m for m in range(1, 9)) * 0.35 + _noise(1.7, 80, 400) * 0.25, 0.35, 0.7),
    "train": lambda: _at(2.4, *((i * 0.27, _soft(_noise(0.17, 300, 2200), 0.02, 0.12) * (1 if i % 4 == 0 else 0.6)) for i in range(8))),
    "rocket": lambda: _soft(_noise(2.6, 45, 700) * np.linspace(0.4, 1, int(RATE * 2.6)), 0.4, 1.0),
    "thunder": lambda: _soft(_noise(2.6, 35, 260) * np.exp(-_time(2.6) * 1.3) + _at(2.6, (0, _soft(_noise(0.12, 400, 4000), 0.002, 0.1) * 0.7)), 0.004, 0.8),
    "bell": lambda: _soft(_ring(880, 1.8, 2.2, ((1, 1), (2.0, 0.6), (2.76, 0.4), (5.4, 0.2))), 0.003, 0.5),
    "phone": lambda: _at(1.5, *((w, _soft(np.sin(2 * np.pi * 1320 * _time(0.32)) * np.sign(np.sin(2 * np.pi * 22 * _time(0.32))) * 0.4, 0.01, 0.05)) for w in (0, 0.48, 0.96))),
    "coin": lambda: _at(0.9, (0, _soft(_ring(1975, 0.2, 9), 0.002, 0.08)), (0.08, _soft(_ring(2637, 0.75, 6), 0.002, 0.3))),
    "drip": lambda: _drops(4, 1.6),
    "bubbles": lambda: _drops(20, 2.4),
    "hum": lambda: _soft(sum(np.sin(2 * np.pi * 100 * m * _time(1.6)) / m for m in (1, 2, 3, 5)) * 0.35 + _noise(1.6, 2500, 7000) * 0.08, 0.2, 0.5),
    "camera": lambda: _at(0.3, (0, _soft(_noise(0.03, 1500, 6000), 0.001, 0.02)), (0.11, _soft(_noise(0.05, 800, 4000), 0.001, 0.04))),
    "stars": lambda: _at(1.9, *((i * 0.17, _soft(_ring(p, 0.7, 7), 0.004, 0.3) * 0.5) for i, p in enumerate((2093, 2637, 3136, 2349, 3520)))),
    "steps": lambda: _at(1.7, *((i * 0.33, _soft(_noise(0.06, 90, 500), 0.004, 0.04)) for i in range(5))),
    "type": lambda: _at(1.2, *((w, _soft(_noise(0.025, 1500, 5000), 0.001, 0.015)) for w in (0, 0.13, 0.22, 0.38, 0.5, 0.61, 0.8, 0.93))),
}

_OF = {  # drawings, and the sound that belongs to them
    "rain": "cloud-with-rain umbrella-with-rain-drops umbrella sun-behind-rain-cloud", "thunder": "cloud-with-lightning cloud-with-lightning-and-rain high-voltage", "wind": "wind-face leaf-fluttering-in-wind tornado kite wind-turbine fog",
    "waves": "water-wave ship sailboat motor-boat speedboat canoe whale spouting-whale dolphin fish tropical-fish shark beach-with-umbrella desert-island anchor submarine", "fire": "fire volcano candle stove", "birds": "bird eagle dove parrot deciduous-tree evergreen-tree national-park",
    "bee": "honeybee bug mosquito fly", "heart": "anatomical-heart red-heart blood-vessel drop-of-blood", "clock": "alarm-clock mantelpiece-clock timer-clock stopwatch hourglass-done hourglass-not-done watch one-oclock two-oclock three-oclock nine-oclock",
    "engine": "automobile taxi bus delivery-truck articulated-lorry tractor motorcycle racing-car sport-utility-vehicle pickup-truck motor-scooter ambulance fire-engine police-car", "train": "locomotive railway-car high-speed-train metro train",
    "rocket": "rocket airplane airplane-departure helicopter comet satellite", "bell": "bell bellhop-bell school church", "phone": "mobile-phone telephone telephone-receiver", "coin": "coin money-bag dollar-banknote euro-banknote bank credit-card shopping-cart",
    "drip": "droplet sweat-droplets potable-water shower glass-of-milk", "bubbles": "teapot pot-of-food test-tube alembic beer-mug soap bottle", "hum": "light-bulb battery electric-plug server charger solar-panel wall-socket", "camera": "camera camera-with-flash",
    "stars": "star glowing-star sparkles full-moon crescent-moon ringed-planet milky-way", "steps": "person-walking person-running hiking-boot footprints", "type": "laptop desktop-computer keyboard memo",
}
_BY_DRAWING = {drawing: name for name, drawings in _OF.items() for drawing in drawings.split()}
_LOUD = {"boom": -17, "gasp": -29, "rise": -26, "slip": -26, "tada": -20, "crickets": -31, "wah": -23, "crunch": -23, "near": -25, "tick": -21, "stream": -24, "steps": -25, "rain": -24, "wind": -21, "waves": -23, "fire": -24, "hum": -28, "engine": -22, "rocket": -21, "bee": -26, "thunder": -16, "heart": -11, "birds": -25, "stars": -25, "camera": -26, "type": -28, "train": -25, "phone": -25, "bell": -23, "clock": -25}


def of(drawing: str | None) -> str | None:
    """The sound of a drawing, if it has one."""
    return _BY_DRAWING.get(drawing or "")


def loudness(name: str) -> float:
    """How loud it is, in decibels. A voice is at about -20 on average, so nothing covers it."""
    return _LOUD.get(name, -22)


def make(name: str, folder: Path) -> Path:
    """The sound as a file. Each one is only worked out once for a video."""
    file = folder / f"{name}.wav"
    if not file.exists():
        folder.mkdir(parents=True, exist_ok=True)
        x = np.asarray(SOUNDS[name](), dtype=float)
        loud = np.sqrt(np.mean(x ** 2))
        x = x * 10 ** (loudness(name) / 20) / max(loud, 1e-9)
        x = 0.5 * np.tanh(x / 0.5)  # single peaks stay soft
        with wave.open(str(file), "wb") as out:
            out.setnchannels(1)
            out.setsampwidth(2)
            out.setframerate(RATE)
            out.writeframes((x * 32767).astype("<i2").tobytes())
    return file
