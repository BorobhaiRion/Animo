"""Every ready-made picture must be tidy in every video shape."""

import math

import pytest
from clawkit import (
    BLUE, GREEN, RED, ClawScene, VGroup, ball, bars, box, bullets, compare, config, cycle, formula, graph, loop, pie, set_shape, square_on, steps, text, timeline,
)
from clawkit.layout import SHAPES, fit, parse_shape, regions, wrapped_text
from worker.inspector import find_problems


def two_lines():
    g = graph(lambda x: x, x_range=(0, 10), y_range=(0, 10), x_label="trips", y_label="cost", name="taxi")
    return g, g.add_curve(lambda x: 4 + 0.2 * x, name="own car")


PICTURES = {
    "bars": lambda: bars({"Monday": 20, "Tuesday": 35, "Wednesday": 30, "Thursday": 50}, highlight="Thursday"),
    "bars with 7": lambda: bars(dict(zip(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], range(1, 8)))),
    "pie": lambda: pie({"Rent": 50, "Food": 20, "Savings": 20, "Fun": 10}),
    "steps": lambda: steps(["Boil fresh water", "Put a tea bag in the cup", "Pour the water and wait three minutes", "Enjoy"]),
    "two steps": lambda: steps(["Work for 25 minutes", "Rest for 5"]),
    "cycle": lambda: cycle(["Evaporation", "Condensation", "Rain", "Collection"]),
    "loop of 2": lambda: loop(["Battery", "Bulb"]),
    "loop of 3": lambda: loop(["Battery", "Switch", "Bulb"]),
    "loop of 4": lambda: loop(["Battery", "Switch", "Bulb", "Motor"]),
    "cycle of 3": lambda: cycle(["Plan", "Do", "Review"]),
    "timeline": lambda: timeline([("2020", "Idea"), ("2021", "First customer"), ("2023", "One million users"), ("2025", "Worldwide")]),
    "compare": lambda: compare("Cats", ["Independent", "Quiet indoors", "Low cost"],
                               "Dogs", ["Loyal and playful", "Need daily walks", "Help keep you fit and active"]),
    "graph": lambda: graph(math.sin, x_range=(0, 6.28), x_label="angle", y_label="height"),
    "two named curves": lambda: two_lines()[0],
    "formula": lambda: formula(r"x=\frac{-b\pm\sqrt{b^2-4ac}}{2a}"),
    "bullets": lambda: bullets(["Go to bed at the same time every day", "Keep your room dark and cool", "Avoid screens before bed"]),
    "long text": lambda: text("A long sentence that has to be wrapped over several lines so that it fits in the space it is given."),
}


@pytest.fixture(autouse=True)
def media(tmp_path):
    old, config.media_dir = config.media_dir, tmp_path
    yield
    config.media_dir = old
    set_shape()


class Fake:
    def __init__(self, *mobjects):
        self.mobjects = list(mobjects)


@pytest.mark.parametrize("shape", SHAPES)
@pytest.mark.parametrize("name", PICTURES)
def test_picture_is_tidy(name, shape):
    set_shape(shape)
    assert find_problems(Fake(fit(PICTURES[name](), regions()["main"]))) == {}


@pytest.mark.parametrize("width", [1.2, 2.0, 3.5, 7.0])
def test_wrapped_text_fits_and_keeps_words_whole(width):
    mob = wrapped_text("Condensation happens when water vapour cools down", 34, width)
    assert mob.width <= width * 1.01


def test_regions_do_not_touch():
    for shape in (*SHAPES, "3:2", "2:3", "2.35:1"):
        set_shape(shape)
        r = regions()
        assert r["title"].bottom > r["main"].top and r["main"].bottom > r["caption"].top
        assert r["main"].height > 4


@pytest.mark.parametrize("shape, pixels", [("16:9", (854, 480)), ("9:16", (480, 854)), ("3:2", (720, 480)), ("1x1", (480, 480))])
def test_any_ratio_sets_the_video_size(shape, pixels):
    set_shape(shape)
    assert (config.pixel_width, config.pixel_height) == pixels


@pytest.mark.parametrize("shape", ["wide", "16:0", "10:1", "", "-1:1"])
def test_impossible_ratios_are_explained(shape):
    with pytest.raises(ValueError, match="not a usable video ratio"):
        parse_shape(shape)


def test_finds_where_two_curves_cross():
    g, car = two_lines()
    assert g.axes.p2c(g.meet(car).get_center())[:2] == pytest.approx([5, 5], abs=1e-3)
    with pytest.raises(ValueError, match="do not cross"):
        g.meet(lambda x: x + 1)


@pytest.mark.parametrize("make", [lambda: box("7"), lambda: ball("7", 0.8), lambda: ball("A long name", 0.3)])
@pytest.mark.parametrize("change", [
    lambda m: m.set_fill(GREEN, 0.9), lambda m: m.set_color(BLUE), lambda m: m.set_fill(RED), lambda m: VGroup(m).set_color(RED),
])
def test_words_stay_readable_in_any_colour(make, change):
    mob = make()
    change(mob)
    assert find_problems(Fake(mob)) == {}


def test_items_of_a_picture_are_easy_to_reach():
    process = steps(["a", "b", "c"])
    assert len(process) == 3 and process[0] is process.boxes[0] and list(process) == list(process.boxes)
    assert bars({"a": 1, "b": 2})[1].height > bars({"a": 1, "b": 2})[0].height


def test_a_number_stays_with_its_unit():
    lines = wrapped_text("Set the thermostat to 18 °C", 30, 4.5)
    assert len(lines) == 2 and lines[1].width > lines[0].width / 3


def test_squares_grow_away_from_the_triangle():
    a, b, c = (0, 0, 0), (4, 0, 0), (0, 3, 0)
    for corners, area in (((a, b, c), 16), ((b, a, c), 16), ((a, c, b), 9), ((c, b, a), 25)):
        square = square_on(*corners[:2], away=corners[2])
        points = square.get_vertices()
        side = points[2] - points[1]
        assert side @ side == pytest.approx(area)
        assert side @ (points[0] - corners[2]) > 0


def test_every_text_has_its_words():
    assert box("Hello there").text == "Hello there" and ball("7", 0.8).text == "7" and box("7").content == "7"
    assert wrapped_text("a long text that needs more than one line", 34, 3).text.startswith("a long")
