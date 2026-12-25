"""Turn sentences into speech with Kokoro. Runs in its own process, with packages of its own.

    python speak.py job.json      {"lines": [[text, voice], ...], "speed": 1, "folder": voice files, "out": folder}

Text becomes phonemes with eSpeak NG, phonemes become sound with the Kokoro model.
"""

from __future__ import annotations

import ctypes
import json
import re
import sys
import wave
from pathlib import Path

RATE = 24000
_LANGUAGES = {"a": b"en-us", "b": b"en", "e": b"es", "f": b"fr", "h": b"hi", "i": b"it", "p": b"pt-br"}
_CLEAN = [(r"[\u00a0\u202f]", " "), (r"(?<=\d)[ ](?=\d{3}\b)", ""), (r"\s*[→⇒]\s*", ", "), (r"[\"“”*_#•]", ""), (r"\s+[–—-]\s+", ", "),
          ("[\U0001F000-\U0001FFFF\u2600-\u27BF\ufe0f\u20e3]", "")]
_SPOKEN = [("×", " times "), ("÷", " divided by "), ("≈", " is about "), (r"(?<=\d)\s*/\s*(?=\d)", " over "), (r"(?<=[\w)])²", " squared"), (r"(?<=[\w)])³", " cubed"),
           *((rf"(?<=\d)\s*{unit}(?![\w/])", f" {word}") for unit, word in (
               ("°\\s*C", "degrees Celsius"), ("°\\s*F", "degrees Fahrenheit"), ("°", "degrees"), ("km/h", "kilometres per hour"), ("km", "kilometres"),
               ("cm", "centimetres"), ("mm", "millimetres"), ("m", "metres"), ("kg", "kilograms"), ("g", "grams"), ("GB", "gigabytes")))]
# How the training of the model wrote English sounds. The longest match goes first.
_ENGLISH = sorted({
    "ʔˌn\u0329": "tn", "ʔn\u0329": "tn", "ʔn": "tn", "ʔ": "t", "a^ɪ": "I", "a^ʊ": "W", "d^ʒ": "ʤ", "e^ɪ": "A", "e": "A", "t^ʃ": "ʧ", "ɔ^ɪ": "Y",
    "ə^l": "ᵊl", "ʲo": "jo", "ʲə": "jə", "ʲ": "", "ɚ": "əɹ", "r": "ɹ", "x": "k", "ç": "k", "ɐ": "ə", "ɬ": "l", "\u0303": "",
}.items(), key=lambda pair: -len(pair[0]))


class Phonemes:
    """eSpeak NG through its library, so no program has to be started."""

    def __init__(self, packages: Path):
        home = packages / "espeakng_loader"
        self.lib = ctypes.cdll.LoadLibrary(str(home / "espeak-ng.dll"))
        self.lib.espeak_TextToPhonemes.restype = ctypes.c_char_p
        self.lib.espeak_TextToPhonemes.argtypes = [ctypes.POINTER(ctypes.c_void_p), ctypes.c_int, ctypes.c_int]
        # 2 means that sound is returned instead of played, although only the phonemes are used here.
        if self.lib.espeak_Initialize(2, 0, str(home).encode(), 0) < 0:
            raise RuntimeError("eSpeak NG could not start")

    def _plain(self, text: str) -> str:
        buffer = ctypes.create_string_buffer(text.encode("utf-8"))
        place, found = ctypes.c_void_p(ctypes.addressof(buffer)), []
        while place.value:
            part = self.lib.espeak_TextToPhonemes(ctypes.byref(place), 1, 0x02 | 0x80 | ord("^") << 8)
            found.append((part or b"").decode("utf-8"))
        return " ".join(f for f in found if f)

    def of(self, text: str, language: str) -> str:
        for pattern, spoken in (*_CLEAN, *(_SPOKEN if language in "ab" else ())):
            text = re.sub(pattern, spoken, text)
        if self.lib.espeak_SetVoiceByName(_LANGUAGES[language]) != 0:
            raise RuntimeError(f"eSpeak NG does not know {_LANGUAGES[language].decode()}")
        parts = re.split(r"([,.;:!?…]+(?=\s|$))", text)  # not the point in 16.7
        result = ""
        for i, part in enumerate(parts):
            if i % 2:
                result = result.rstrip() + part[0] + " "
            elif part.strip():
                result += re.sub(r"\([a-z\-]+\)", "", self._plain(part.strip()))  # eSpeak marks foreign words with (en)
        if language in "ab":
            result = result.replace("e^ə", "ɛː") if language == "b" else result
            for old, new in _ENGLISH:
                result = result.replace(old, new)
            result = re.sub(r"(\S)\u0329", r"ᵊ\1", result).replace("\u0329", "")
            changes = (("iə", "ɪə"), ("ə^ʊ", "Q")) if language == "b" else (
                ("o^ʊ", "O"), ("ɜːɹ", "ɜɹ"), ("ɜː", "ɜɹ"), ("ɪə", "iə"), ("ː", ""))
            for old, new in changes:
                result = result.replace(old, new)
        return result.replace("^", "").strip()


def main(job_file: str) -> None:
    job = json.loads(Path(job_file).read_text("utf-8"))
    folder, out = Path(job["folder"]), Path(job["out"])
    sys.path.insert(0, str(folder / "packages"))
    import numpy as np
    import onnxruntime

    options = onnxruntime.SessionOptions()
    options.log_severity_level = 3
    model = onnxruntime.InferenceSession(str(folder / "model.onnx"), options, providers=["CPUExecutionProvider"])
    inputs = [i.name for i in model.get_inputs()]
    vocabulary = json.loads((folder / "tokenizer.json").read_text("utf-8"))["model"]["vocab"]
    phonemes, styles, results = Phonemes(folder / "packages"), {}, []
    for number, (text, voice) in enumerate(job["lines"]):
        if voice not in styles:
            styles[voice] = np.fromfile(folder / "voices" / f"{voice}.bin", dtype=np.float32).reshape(-1, 1, 256)
        tokens = [vocabulary[c] for c in phonemes.of(text, voice[0]) if c in vocabulary][:508]
        if tokens:
            values = [np.array([[0, *tokens, 0]], dtype=np.int64), styles[voice][len(tokens)], np.array([job["speed"]], dtype=np.float32)]
            sound = model.run(None, dict(zip(inputs, values)))[0].reshape(-1)
        else:
            sound = np.zeros(RATE // 5, dtype=np.float32)
        sound = _trim(np, sound)
        file = out / f"line{number}.wav"
        with wave.open(str(file), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(RATE)
            w.writeframes((np.clip(sound, -1, 1) * 32767).astype("<i2").tobytes())
        results.append({"file": str(file), "seconds": round(len(sound) / RATE, 3)})
    (out / "speech-result.json").write_text(json.dumps(results), "utf-8")


def _trim(np, sound):
    """Without the silence before and after the sentence."""
    loud = np.flatnonzero(np.abs(sound) > 0.01)
    if not len(loud):
        return sound
    return sound[max(0, loud[0] - RATE // 50): loud[-1] + RATE // 10]


if __name__ == "__main__":
    main(sys.argv[1])
