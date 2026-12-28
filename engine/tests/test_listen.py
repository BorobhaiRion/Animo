"""Voice input: the recording of the window becomes text, silence says so, and nothing of it is kept."""

import base64
import io
import wave

import numpy as np
import pytest
from generator import listen
from generator.models import ModelError
from generator.studio import Studio, UserError


def recording(sound: np.ndarray, rate: int = 48000) -> bytes:
    file = io.BytesIO()
    with wave.open(file, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes(sound.astype("<i2").tobytes())
    return file.getvalue()


TONE = 8000 * np.sin(np.arange(48000 * 2) / 48000 * 2 * np.pi * 300)


def test_a_recording_gets_the_right_length_and_a_limit():
    assert abs(len(listen.samples(recording(TONE))) - 2 * listen.RATE) < 200
    assert len(listen.samples(recording(np.zeros(8000 * 100), 8000))) == listen.LONGEST * listen.RATE
    with pytest.raises(ModelError, match="can't be read"):
        listen.samples(b"this is no sound")


def test_silence_and_a_click_are_not_sent_to_the_model():
    assert listen.to_text(recording(np.zeros(96000))) == "" == listen.to_text(recording(TONE[:4000]))


@pytest.fixture
def studio(tmp_path, monkeypatch):
    monkeypatch.setattr(listen, "is_installed", lambda: True)
    return Studio(tmp_path / "app")


def test_the_app_answers_with_words_or_a_clear_hint(studio, monkeypatch):
    heard = []
    monkeypatch.setattr(studio._ear, "write", lambda sound, language, more=False: heard.append((sound, language)) or ("Show the sun." if sound == b"abc" else ""))
    assert studio.listen(base64.b64encode(b"abc").decode()) == "Show the sun."
    studio.set_defaults({"speaks": "es"})
    with pytest.raises(UserError, match="didn't hear anything"):
        studio.listen("")
    assert [language for _, language in heard] == ["en", "es"]
    with pytest.raises(UserError):
        studio.set_defaults({"speaks": "klingon"})
    monkeypatch.setattr(listen, "is_installed", lambda: False)
    with pytest.raises(UserError, match="Download voice input"):
        studio.listen("")


@pytest.mark.skipif(not listen.is_installed(), reason="voice input is not downloaded here")
def test_whisper_starts_and_leaves_nothing_behind():
    listen.to_text(recording(TONE))
    assert not list((listen.DATA / "app/work").glob("listen-*"))


def test_nothing_that_was_already_heard_gets_lost(monkeypatch):
    """The last pass once left out a whole sentence. Then it has to listen again and look at everything."""
    ear, asked = listen.Ear(), []
    answers = iter(["Show the sun. Then the moon", "The moon", "Show the sun.", "Show the sun. Then the moon rises.", "Make it red."])
    monkeypatch.setattr(ear, "_pass", lambda sound, language, part: asked.append(part) or next(answers))
    ear.write(recording(TONE), more=True)
    assert ear.write(recording(TONE), more=True) == "Show the sun. Then the moon"  # nor while somebody speaks
    assert ear.write(recording(TONE)) == "Show the sun. Then the moon rises." and asked[-1] == 1500
    assert ear.write(recording(TONE)) == "Make it red." and len(asked) == 5  # the next recording has nothing to do with it


def test_a_broken_ear_is_replaced_and_live_passes_never_complain(studio, monkeypatch):
    def broken(*_):
        raise ModelError("stopped")

    monkeypatch.setattr(studio._ear, "write", broken)
    monkeypatch.setattr(listen, "to_text", lambda sound, language: "Show the sun.")
    assert studio.listen("YWJj", more=True) == "" and studio.listen("YWJj") == "Show the sun."
