"""Sound effects are quiet, clean and end; small movements leave everything where it was; and a PDF becomes text with its tables."""

import base64
import wave
import zlib

import numpy as np
import pytest
from clawkit import film, known, sound
from clawkit.stage import drawing_for
from generator import data
from generator.studio import Studio, UserError
from manim import Square

from test_film import play


@pytest.mark.parametrize("name", sound.SOUNDS)
def test_every_sound_is_short_quiet_and_without_a_click(name, tmp_path):
    with wave.open(str(sound.make(name, tmp_path))) as file:
        x = np.frombuffer(file.readframes(file.getnframes()), "<i2") / 32767
    assert 0.04 < len(x) / sound.RATE < 4 and 0.05 < abs(x).max() <= 0.51 and max(abs(x[0]), abs(x[-1])) < 0.01


def test_drawings_bring_their_sounds():
    assert sound.of(drawing_for("red car")) == "engine" and sound.of(drawing_for("heart")) == "heart" and sound.of(drawing_for("table")) is None
    from clawkit_words import _names

    assert all(d in _names() for d in sound._BY_DRAWING) and set(sound._OF) <= set(sound.SOUNDS)


@pytest.mark.parametrize("how", ["sway", "float", "turn", "beat"])
def test_small_life_ends_where_it_began(how):
    thing = Square().shift([1, 2, 0])
    before = thing.get_center().copy(), thing.width
    alive = film.Alive(thing, how, 3)
    alive.begin()
    for t in np.linspace(0, 1, 40):
        alive.interpolate(t)
    assert np.allclose(thing.get_center(), before[0], atol=1e-6) and (how == "turn" or thing.width == pytest.approx(before[1], abs=1e-6))


def test_a_check_makes_no_sound(tmp_path):
    heard = []

    def construct(self):
        self.add_sound = lambda *a, **k: heard.append(a)
        s = self.stage
        s.add("car", "red car", at="left")
        s.add("tree", "tree", at="right")
        s.show()
        s.glow("car")

    known.sounds = False
    play(tmp_path, construct)
    assert not heard
    known.sounds = True
    try:
        play(tmp_path, construct)
    finally:
        known.sounds = False
    assert len(heard) >= 4


def test_effects_stay_behind_the_voice(tmp_path):
    gains = []

    def construct(self):
        self.add_sound = lambda file, time_offset=0, gain=None: gains.append(gain) if "sounds" in str(file) else None
        self.hear("pop")
        self.say("Somebody explains this.")
        self.hear("pop")
        self.wait(3)
        self.hear("pop")

    known.sounds, known.speech[:] = True, [{"file": "voice.wav", "seconds": 2.0}]
    try:
        play(tmp_path, construct)
    finally:
        known.sounds = False
        known.speech.clear()
    assert gains[1] <= -15 and gains[0] == gains[2] > -10


def make_pdf(pages: list[list[tuple[int, int, int, str]]]) -> bytes:
    """A small PDF: for each page (x, y, size, words)."""
    objects = [b"<< /Type /Catalog /Pages 2 0 R >>", b"", b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"]
    kids = []
    for page in pages:
        stream = zlib.compress("\n".join(f"BT /F1 {size} Tf {x} {y} Td ({words}) Tj ET" for x, y, size, words in page).encode("latin-1"))
        objects.append(b"<< /Length %d /Filter /FlateDecode >>\nstream\n" % len(stream) + stream + b"\nendstream")
        objects.append(b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R >> >> /Contents %d 0 R >>" % len(objects))
        kids.append(len(objects))
    objects[1] = b"<< /Type /Pages /Count %d /Kids [%s] >>" % (len(kids), b" ".join(b"%d 0 R" % k for k in kids))
    out, places = b"%PDF-1.4\n", []
    for i, body in enumerate(objects, 1):
        places.append(len(out))
        out += b"%d 0 obj\n" % i + body + b"\nendobj\n"
    start = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1) + b"".join(b"%010d 00000 n \n" % p for p in places)
    return out + b"trailer << /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF" % (len(objects) + 1, start)


RIVER = make_pdf([
    [(60, 780, 26, "How a dam works"), (60, 730, 17, "The wall"), (60, 700, 11, "A dam is a thick wall across a river, and it keeps the wa-"), (60, 686, 11, "ter back until people need power in their homes and schools."),
     (60, 30, 9, "Town office, page 1")],
    [(60, 780, 17, "Our station"), (60, 750, 11, "The table shows how much electricity the station made in three years."),
     *((x, 720 - 16 * i, 11, c) for i, row in enumerate((("Year", "Electricity"), ("2022", "79"), ("2023", "91"), ("2024", "96"))) for x, c in zip((60, 300), row)),
     (60, 600, 17, "References"), (60, 580, 11, "Smith, J. Water power. 2019."), (60, 30, 9, "Town office, page 2")]])


@pytest.fixture
def studio(tmp_path):
    return Studio(tmp_path / "app")


def test_a_pdf_becomes_headings_sentences_and_a_table(studio):
    found = studio.look_into({"name": "dam.pdf", "text": "", "pdf": base64.b64encode(RIVER).decode()})
    assert found["title"] == "How a dam works" and "keeps the water back" in found["text"]
    assert "Smith" not in found["text"] and "Town office" not in found["text"]
    table = data.read(found["text"], "dam.pdf").tables[0]
    assert table.headers == ["Year", "Electricity"] and [r[1] for r in table.rows] == ["79", "91", "96"]
    assert any(i["kind"] != "text" for i in found["ideas"])
    assert not list((studio.home / "work").glob("pdf-*"))  # nothing is left behind


@pytest.mark.parametrize("sent, says", [(b"no pdf at all", "can't be read"), (make_pdf([[(60, 700, 11, "Scan")]]), "only pictures")])
def test_a_bad_pdf_gets_a_clear_answer(studio, sent, says):
    with pytest.raises(UserError, match=says):
        studio.look_into({"name": "x.pdf", "pdf": base64.b64encode(sent).decode()})


def test_who_made_a_document_is_not_what_it_says():
    text = "# Dams\n\nThis brochure was prepared by the town office in March 2026. A dam is a thick wall across a river. As we see in figure 3, it is high. The water behind it stores energy like a battery."
    said = [s for _, s in data.candidates(data.read(text, "dam.pdf"))]
    assert said == ["A dam is a thick wall across a river.", "The water behind it stores energy like a battery."]
