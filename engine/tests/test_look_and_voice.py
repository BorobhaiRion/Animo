"""Styles, drawings, the spoken voice and subtitle files."""

import json

import clawkit
import clawkit_words
import pytest
from clawkit import bars, box, config, cycle, icon, icons, inside, known, loop, machine, pictures, row, set_shape, steps, theme
from clawkit.geometry import contrast
from clawkit.layout import SHAPES, fit, regions
from generator import voice
from generator.pipeline import ROOT, run_worker
from generator.subtitles import to_srt
from test_parts import Fake
from worker.inspector import find_problems


@pytest.fixture(autouse=True)
def night(tmp_path):
    old, config.media_dir = config.media_dir, tmp_path
    set_shape()
    known.presenter = False
    yield
    clawkit.use_style("night")
    known.presenter = False
    config.media_dir = old


# -- styles ----------------------------------------------------------------------------


@pytest.mark.parametrize("style", theme.STYLES)
def test_every_colour_can_be_read_on_its_background(style):
    clawkit.use_style(style)
    assert contrast(theme.INK, theme.BACKGROUND) > 7 and contrast(theme.INK, theme.PANEL) > 7
    assert contrast(theme.MUTED, theme.BACKGROUND) > 4
    assert all(contrast(accent, theme.BACKGROUND) > 3.3 for accent in theme.ACCENTS)
    assert clawkit.BLUE == theme.ACCENTS[0] and clawkit.WHITE == theme.INK


def test_app_and_engine_know_the_same_styles():
    from generator.studio import STYLES
    screen = (ROOT / "apps/desktop/src/Options.tsx").read_text("utf-8")
    assert set(STYLES) == set(theme.STYLES)
    for name, (background, ink, *_) in theme.STYLES.items():
        assert f'id: "{name}"' in screen and background in screen and ink in screen


def test_a_scene_changes_its_colours_with_the_style(tmp_path):
    code = '''from clawkit import *
class Video(ClawScene):
    def construct(self):
        self.title("Style")
        line = Line(LEFT, RIGHT)
        self.show(VGroup(line, Square(color=WHITE).shift(UP), box("Hi").shift(DOWN)))
        assert line.get_stroke_color().to_hex().upper() == "#17324D"
        self.say("Dark lines on white paper.")
'''
    result = run_worker({"action": "check", "code": code, "shape": "16:9", "style": "paper"}, tmp_path, 60)
    assert result["ok"], result["error"]
    assert result["issues"] == []


def test_words_in_a_shape_never_disappear():
    from clawkit import WHITE, YELLOW, Square
    light = Square(2, color=WHITE, fill_opacity=1)
    assert find_problems(Fake(light, inside(light, "7", color=WHITE))) == {}
    assert find_problems(Fake(Square(2, color=YELLOW, fill_opacity=1), inside(Square(2, color=YELLOW, fill_opacity=1), "7", color=YELLOW))) == {}


# -- drawings --------------------------------------------------------------------------

needs_icons = pytest.mark.skipif(not clawkit_words._all(), reason="the drawings are not installed")


@needs_icons
def test_everyday_words_find_a_drawing():
    names = clawkit_words._names()
    assert {v for v in clawkit_words._SAME.values() if v not in names} == set()
    for word, name in {"car": "automobile", "Batteries": "battery", "light bulb": "light-bulb", "polar bear": "polar-bear", "Tennis ball": "tennis",
                       "Boil water": "cooking", "THE SUN": "sun"}.items():
        assert clawkit_words.find(word) == name, word
    assert clawkit_words.find("Polar bear club", exact=True) is None and clawkit_words.find("inflation") is None and clawkit_words.find("") is None


@needs_icons
def test_a_word_without_a_drawing_becomes_a_box():
    assert icon("inflation").text == "inflation" and not pictures.has_picture(icon("inflation"))
    assert pictures.has_picture(icon("egg", label="Egg")) and icon("egg", label="Egg").words.text == "Egg"


@needs_icons
def test_boxes_get_drawings_only_if_all_have_one():
    assert all(hasattr(b, "picture") for b in loop(["Battery", "Bulb"]))
    assert not any(hasattr(b, "picture") for b in loop(["Battery", "Inflation"]))
    assert [hasattr(b, "picture") for b in steps(["Mix", "Bake"], icons=["bowl", "nothing at all"])] == [True, False]


@needs_icons
@pytest.mark.parametrize("shape", SHAPES)
@pytest.mark.parametrize("make", [
    lambda: steps(["Boil the water", "Add tea", "Wait for 3 minutes", "Enjoy"], icons=["fire", "tea", "clock", "cup"]), lambda: loop(["Battery", "Bulb"]),
    lambda: cycle(["Egg", "Caterpillar", "Butterfly"]), lambda: machine(["Milk", "Heat"], "Dairy", ["Cheese"]),
    lambda: row(icon("sun", 2, "Sun"), icon("earth", 1.5, "Earth")), lambda: box("A long text next to a picture", icon="cat", beside=True),
])
def test_drawings_are_tidy(shape, make):
    set_shape(shape)
    assert find_problems(Fake(fit(make(), regions()["main"]))) == {}


@pytest.mark.parametrize("shape", ["16:9", "9:16", "1:1", "4:5"])
@pytest.mark.parametrize("make", [lambda: loop(["Battery", "Bulb"]), lambda: cycle(["Egg", "Caterpillar", "Butterfly"]), lambda: cycle(["Plan", "Do", "Check", "Act"])])
def test_nothing_overlaps_next_to_a_person(shape, make):
    set_shape(shape)
    known.presenter = True
    found = find_problems(Fake(fit(make(), regions()["right"])))
    assert {key[0] for key in found} <= {"tiny"}  # the checker may ask for fewer or shorter words, but nothing collides


# -- voice and subtitles ---------------------------------------------------------------

SAID = [{"kind": "title", "text": "Tea", "who": "", "start": 0.0}, {"kind": "say", "text": "Boil water.", "who": "", "start": 1.5},
        {"kind": "talk", "text": "Hi!", "who": "1", "start": 4.0}, {"kind": "talk", "text": "Hello!", "who": "2", "start": 5.0},
        {"kind": "say", "text": "Done.", "who": "", "start": 3661.0}]


def test_people_in_the_video_get_their_own_voices():
    cast = voice.speakers([s for s in SAID if s["kind"] != "title"], "bf_emma")
    assert cast == ["bf_emma", "bm_george", "bm_george", "bf_emma"]  # only one other British voice
    cast = voice.speakers([s for s in SAID if s["kind"] != "title"], "af_heart")
    assert cast[0] == cast[3] == "af_heart" and len(set(cast)) == 3


def test_subtitles_follow_the_sentences():
    blocks = to_srt(SAID, 3665).split("\n\n")
    assert blocks[0] == "1\n00:00:01,500 --> 00:00:03,950\nBoil water."
    assert "00:00:05,000 --> 00:00:12,000\nHello!" in blocks[2] and "01:01:01,000 --> 01:01:04,950\nDone." in blocks[3]


def test_the_voice_list_is_complete():
    manifest = json.loads((ROOT / "models/voice.json").read_text("utf-8"))
    files = {f["path"] for f in manifest["files"]}
    assert {f"voices/{v[0]}.bin" for v in voice.VOICES} <= files and manifest["size"] == sum(f["size"] for f in manifest["files"])
    assert all(len(f["sha256"]) == 64 and f["url"].startswith("https://") for f in manifest["files"])
    with pytest.raises(ValueError, match="from the list"):
        voice.check("../../secret")


@pytest.mark.skipif(not voice.is_installed(), reason="the voice is not installed")
def test_captions_are_spoken_when_they_appear(tmp_path):
    code = '''from clawkit import *
class Video(ClawScene):
    def construct(self):
        self.title("Tea")
        self.show(steps(["Boil", "Pour"]))
        self.say("First we boil one litre of fresh water, and then we wait until it is really hot.")
        self.say("Pour it.")
'''
    job = {"code": code, "shape": "16:9", "quality": "480p", "fps": 10}
    checked = run_worker({**job, "action": "check"}, tmp_path / "a", 60)
    speech = voice.speech_for(checked["said"], "af_heart", tmp_path / "v")
    assert len(speech) == 2 and 3 < speech[0]["seconds"] < 9 and 0.3 < speech[1]["seconds"] < 2
    result = run_worker({**job, "action": "render", "speech": speech}, tmp_path / "r", 60)
    assert result["ok"], result["error"]
    _, first, second = (s["start"] for s in result["said"])
    assert second - first >= speech[0]["seconds"]  # the next sentence waits for the voice
    import av
    with av.open(result["video"]) as film:
        assert [s.type for s in film.streams] == ["video", "audio"]


@pytest.mark.skipif(not voice.is_installed(), reason="the voice is not installed")
def test_text_is_read_like_a_person_would():
    import sys
    sys.path.insert(0, str(ROOT / "engine/voice"))
    import speak
    phonemes = speak.Phonemes(voice.FOLDER / "packages")
    known = json.loads((voice.FOLDER / "tokenizer.json").read_text("utf-8"))["model"]["vocab"]
    assert phonemes.of("Life is like a box of chocolates.", "a") == "lˈIf ɪz lˈIk ə bˈɑks ʌv ʧˈɑkləts."
    for symbol, words in {"16.7%": "sixteen point seven percent", "a²": "a squared", "18 °C": "eighteen degrees Celsius", "6 / 36": "six over thirty six", "5 000": "five thousand"}.items():
        assert phonemes.of(symbol, "a").replace("ˈ", "").replace("ˌ", "") == phonemes.of(words, "a").replace("ˈ", "").replace("ˌ", ""), symbol
    assert len({phonemes.of("Les nuages sont blancs.", language) for language in "afe"}) == 3  # each language sounds different
    assert all(c in known for c in phonemes.of("L'eau s'évapore, puis il pleut !", "f") if c != "-")


@needs_icons
def test_drawings_change_and_fly(tmp_path):
    code = '''from clawkit import *
class Video(ClawScene):
    def construct(self):
        self.title("Butterfly")
        egg = self.show(icon("egg", label="Egg"))
        self.say("An egg.")
        butterfly = icon("butterfly", label="Butterfly")
        self.change(egg, butterfly)
        before = butterfly.get_center()
        self.say("A butterfly.")
        cat = icon("cat").shift(LEFT * 3)
        dog = icon("dog").move_to(cat)
        self.play(FadeIn(cat))
        self.play(ReplacementTransform(cat, dog))
        assert dog in self.mobjects and cat not in self.mobjects
        self.play(fly(butterfly, direction=UP, speed=0.5))
        assert egg not in self.mobjects and np.linalg.norm(butterfly.get_center() - before) > 1.5
        self.say("It flies away.")
'''
    result = run_worker({"action": "check", "code": code, "shape": "16:9"}, tmp_path, 60)
    assert result["ok"], result["error"]
    assert result["issues"] == []
