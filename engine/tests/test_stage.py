"""The stage: people say where things belong, and it finds places where nothing overlaps or leaves the screen."""

import itertools

import pytest
from clawkit import ClawScene, config, set_shape
from clawkit.layout import regions
from clawkit.stage import _split
from clawkit_words import colour_in, drawing_for, is_known, is_shape


def play(tmp_path, shape, body):
    class Video(ClawScene):
        def construct(self):
            body(self, self.stage)

    old = config.media_dir
    config.media_dir, config.dry_run, config.disable_caching, config.verbosity = tmp_path, True, True, "ERROR"
    set_shape(shape, fps=4)
    config.frame_rate = 4
    try:
        scene = Video()
        scene.render()
        return scene
    finally:
        config.media_dir, config.dry_run = old, False


def box(actor):
    g = actor.group
    return g.get_left()[0], g.get_bottom()[1], g.get_right()[0], g.get_top()[1]


def overlap(a, b):
    return min(a[2], b[2]) - max(a[0], b[0]) > 0.02 and min(a[3], b[3]) - max(a[1], b[1]) > 0.02


CROWD = [("sun", "sun", "top right"), ("house", "house", "left"), ("tree", "tree", "next to house"), ("car", "car", "right of tree"), ("bird", "bird", "above house"),
         ("dog", "dog", "middle"), ("cat", "cat", "middle"), ("cloud", "cloud", "above car"), ("fish", "fish", "bottom")]


@pytest.mark.parametrize("shape", ["16:9", "9:16", "1:1", "4:5"])
def test_nothing_overlaps_and_everything_fits(tmp_path, shape):
    def body(self, s):
        for i, (name, drawing, at) in enumerate(CROWD):
            s.add(name, drawing, at=at, size=["small", "medium", "large"][i % 3], words=name if i % 2 else "")
            if i in (3, 8):
                s.show()

    scene = play(tmp_path, shape, body)
    actors, area = list(scene.stage.actors.values()), regions()["main"]
    for a, b in itertools.combinations(actors, 2):
        assert not overlap(box(a), box(b)), (a.name, b.name)
    for a in actors:
        x0, y0, x1, y1 = box(a)
        assert area.left - 0.05 < x0 and x1 < area.right + 0.05 and area.bottom - 0.05 < y0 and y1 < area.top + 0.05, a.name


def test_relations_mean_what_they_say(tmp_path):
    def body(self, s):
        s.add("mountain", "mountain", size="large")
        s.add("lava", "fire", at="inside the mountain", size="medium")
        s.add("cloud", "cloud", at="on top of mountain", size="small")
        s.add("tree", "tree", at="left of mountain", size="small")
        s.show()
        s.move("tree", "right of mountain")

    a = play(tmp_path, "16:9", body).stage.actors
    m, lava = box(a["mountain"]), box(a["lava"])
    assert m[0] < lava[0] and lava[2] < m[2] and m[1] < lava[1] and lava[3] < m[3]
    assert box(a["cloud"])[1] >= m[3] - 0.05 and box(a["tree"])[0] > m[2]


def test_five_people_shake_ten_hands(tmp_path):
    counted = []

    def body(self, s):
        s.add("people", "person", count=5)
        s.show()
        counted.append(s.connect_all("people"))
        s.connect_all("nobody")
        s.shake("nobody")  # an unknown name must not end the video
        s.flow("people", "nobody")

        s.shrink("people")

    a = play(tmp_path, "1:1", body).stage.actors["people"]
    lines, *people = a.thing
    assert counted == [10] and len(lines) == 10
    centres = {tuple(p.get_center().round(1)[:2]) for p in people}
    assert {tuple(end.round(1)[:2]) for line in lines for end in (line.get_start(), line.get_end())} == centres  # the lines went along


@pytest.mark.parametrize("place, meaning", [
    ("left", ("left", "")), ("on the left side", ("left", "")), ("top right corner", ("top right", "")), ("inside the bank", ("inside", "bank")), ("to the right of bank", ("right of", "bank")),
    ("beneath the bank", ("below", "bank")), ("on top of bank", ("on", "bank")), ("somewhere", ("middle", "")), ("left of moon", ("left", "")), ("in the middle of bank", ("inside", "bank")),
    ("coming out of bank", ("above", "bank")), ("flowing down the bank", ("below", "bank")), ("somewhere around there by the bank", ("next to", "bank")),
])
def test_places_in_words(place, meaning):
    assert _split(place, ["bank"]) == meaning


@pytest.mark.parametrize("wish, name", [
    ("bank", "bank"), ("glowing light bulb", "light-bulb"), ("small red heart", "red-heart"), ("a cut through a mountain", None), ("plastic bottle", "bottle"), ("savings account", None), ("solar panel", "solar-panel"), ("solar energy", "sun"), ("sound wave", "sine-wave"), ("piggy bank", "money-bag"), ("fuse box", None),
    ("water tank", "water-tank"), ("traffic light", "traffic-signal"), ("CO2", "carbon-dioxide"), ("the inside of a volcano", "volcano-inside"), ("a cut through a cake", None), ("power plant", "factory"), ("glass of water", "tumbler-glass"), ("slice of bread", "bread"), ("bank building", "bank"), ("sun rays", "sun"), ("ice cube", "ice"),
    ("crowd of people", "busts-in-silhouette"), ("orange", "tangerine"), ("orange circle", "orange-circle"), ("heart", "anatomical-heart"), ("grey heart", "grey-heart"),
    ("a red post box on a short pole with a dark slot", None), ("human body", "person-standing"), ("rainbow arc", "rainbow"), ("seven rainbow bands", "rainbow"), ("rubber band", None), ("red jacket", "coat"), ("page facing up", "page-facing-up"), ("small mesh", "filter"), ("new roof", "roof"), ("wall socket", "wall-socket"), ("hot stove", "stove"), ("charger block", "charger"), ("finger", "index-pointing-up"), ("hive", "beehive"), ("a dark line splitting the mountain", None), ("flying bird", "bird"), ("yellow bolt", "high-voltage"), ("rusty bolt", "nut-and-bolt"), ("sticky web", "spider-web"), ("a nest", "nest-with-eggs"),
])
def test_words_for_drawings(wish, name):
    assert drawing_for(wish) == name


def test_simple_shapes_need_no_drawing():
    assert is_shape("red circle") and is_shape("blue pool") and is_shape("blue tube") and is_shape("wire") and not is_shape("a red circle inside a large machine") and is_known("red dots")


def test_a_colour_is_respected(tmp_path):
    from clawkit.stage import Stage

    def main_colour(wish):
        parts = Stage._draw(wish).family_members_with_points()
        return max(parts, key=lambda m: m.width * m.height).get_fill_color().to_rgb()

    set_shape("16:9")
    red, blue = main_colour("red glowing liquid"), main_colour("water")
    assert red[0] > red[2] and blue[2] > blue[0]


def test_a_fire_below_a_balloon_is_not_under_the_ground(tmp_path):
    def body(self, s):
        s.add("ground", "ground", at="bottom", size="large")
        s.add("balloon", "balloon", at="on ground", size="large")
        s.show()
        s.add("fire", "fire", at="below balloon", size="small")
        s.show()

    a = play(tmp_path, "16:9", body).stage.actors
    assert box(a["ground"])[3] <= box(a["fire"])[1] + 0.05 and box(a["fire"])[3] <= box(a["balloon"])[1] + 0.05


def test_who_leaves_does_not_pull_the_others_along(tmp_path):
    def body(self, s):
        s.add("table", "red box", at="left", size="large")
        s.add("cup", "teacup", at="on table", size="small")
        s.show()
        s.move("table", "right")
        s.leave("table")
        s.show()

    assert list(play(tmp_path, "1:1", body).stage.actors) == ["cup"]


def test_scenery_is_wide_and_things_can_float_on_it(tmp_path):
    from clawkit_words import scenery_for

    assert scenery_for("blue water") == "water" and scenery_for("glass of water") is None and scenery_for("a drop of water") is None and scenery_for("the ground") == "ground"

    def body(self, s):
        s.add("sea", "water", at="bottom", size="large")
        s.add("ice", "ice", at="on sea", size="small")
        s.show()

    a = play(tmp_path, "16:9", body).stage.actors
    sea, ice = box(a["sea"]), box(a["ice"])
    assert sea[2] - sea[0] > 2.5 * (sea[3] - sea[1]) and sea[1] < ice[1] < sea[3] < ice[3] and sea[0] < ice[0] and ice[2] < sea[2]


def test_dots_are_seen_in_water_of_their_colour(tmp_path):
    def body(self, s):
        s.add("sea", "water", size="large")
        s.add("dots", "blue dots", at="inside sea", count=6)
        s.show()

    a = play(tmp_path, "16:9", body).stage.actors
    assert min(a["dots"].thing[0].get_fill_color().to_rgb()) > 0.7


def test_something_that_rises_visibly_goes_up(tmp_path):
    heights = []

    def body(self, s):
        s.add("ground", "ground", at="bottom", size="large")
        s.add("balloon", "balloon", at="on ground", size="medium")
        s.show()
        for _ in range(2):
            heights.append(box(s.actors["balloon"])[1] - box(s.actors["ground"])[3])
            s.move("balloon", "top")

    play(tmp_path, "16:9", body)
    assert heights[0] < 0.2 and heights[1] > 0.8


def test_an_arrow_goes_over_what_stands_in_the_way(tmp_path):
    def body(self, s):
        for name, at in (("a", "left"), ("b", "middle"), ("c", "right")):
            s.add(name, "red circle", at=at)
        s.show()
        s.connect("a", "c")
        s.connect("a", "b")

    s = play(tmp_path, "16:9", body).stage
    assert s._links["a", "c"].get_top()[1] > s.actors["b"].group.get_top()[1] > s._links["a", "b"].get_top()[1]


def test_the_ground_is_as_wide_as_what_stands_on_it(tmp_path):
    def body(self, s):
        s.add("ground", "ground", at="bottom", size="medium")
        for i in range(4):
            s.add(f"tree {i}", "tree", at="on ground", size=1.0 + i * 0.7, words=f"{i} m")
        s.show()

    s = play(tmp_path, "16:9", body).stage
    trees = [box(s.actors[f"tree {i}"]) for i in range(4)]
    ground = box(s.actors["ground"])
    assert ground[0] < trees[0][0] and ground[2] > trees[-1][2]
    heights = [s.actors[f"tree {i}"].thing.height for i in range(4)]
    assert heights[3] / heights[0] == pytest.approx(3.1, abs=0.05)


def test_some_things_have_a_colour_of_their_own():
    assert [colour_in(w) for w in ("lava", "blue lava", "vein", "red heart", "orange", "orange car", "bank", "golden liquid", "blue earth", "red earth")] == ["red", "blue", "blue", None, None, "orange", None, "yellow", None, "red"]
    assert is_shape("artery") and not is_shape("bank")


def test_the_earth_spins_and_stays_where_it_is(tmp_path):
    def body(self, s):
        s.add("earth", "earth", at="left", words="Earth")
        s.add("sun", "sun", at="right")
        s.show()
        body.before = box(s.actors["earth"])
        s.spin("earth")

    s = play(tmp_path, "16:9", body).stage
    assert box(s.actors["earth"]) == pytest.approx(body.before, abs=0.02)


@pytest.mark.parametrize("shape", ["16:9", "9:16", "1:1"])
def test_many_things_in_one_place_make_rows(tmp_path, shape):
    def body(self, s):
        for i, thing in enumerate(["earth", "moon", "sun", "car", "bus", "apple", "honey", "leaf", "heart", "person"]):
            s.add(thing, thing, at="middle" if i < 6 else "bottom", words=f"A nice {thing}")
        s.show()

    s = play(tmp_path, shape, body).stage
    area, boxes = regions()["main"], [box(a) for a in s.actors.values()]
    assert all(b[0] > area.left - 0.1 and b[2] < area.right + 0.1 and b[1] > area.bottom - 0.1 and b[3] < area.top + 0.1 for b in boxes)


def test_the_others_make_room_for_a_ring(tmp_path):
    counted = []

    def body(self, s):
        s.add("people", "person", at="left", size="small", count=5)
        s.add("hands", "handshake", at="right of people", size="small", count=10)
        s.add("card", s.card("Hello"), at="bottom")
        s.show()
        counted.extend(s.connect_all(name) for name in ("people", "people", "card"))

    s = play(tmp_path, "16:9", body).stage
    people, hands = box(s.actors["people"]), box(s.actors["hands"])
    assert counted == [10, 0, 0] and people[2] < hands[0]


def test_travelling_things_are_noted_for_the_viewer(tmp_path):
    def body(self, s):
        self.travels = []
        s.add("sun", "sun", at="top")
        s.add("panel", "solar panel", at="bottom")
        s.add("electrons", "blue dot", at="inside panel", count=2)
        s.show()
        s.flow("sun", "panel", "yellow rays")

    scene = play(tmp_path, "16:9", body)
    sun, panel = (scene.stage.actors[n].thing.get_center()[1] for n in ("sun", "panel"))
    assert len(scene.travels) == 5 and all(panel < dot.get_center()[1] < sun for dot in scene.travels)
    assert scene.stage.actors["electrons"].thing[0].get_fill_color() != scene.stage.actors["panel"].thing.family_members_with_points()[0].get_fill_color()


def test_what_is_no_longer_needed_makes_room(tmp_path):
    scales, names = [], [f"Tower number {i}" for i in range(9)]

    def body(self, s):
        s.add("tree", "tree", at="bottom", size="large")
        s.show()
        for name in names:
            self.next_step()
            s.add(name, "house", at="on tree" if name == names[0] else "top", size="huge", words=name)
            s.show()
            s.glow("tree")
            scales.append(s.actors["tree"].scale)

    s = play(tmp_path, "16:9", body).stage
    assert min(scales) > 0.45 and {"tree", names[-1].lower()} <= set(s.actors) and len(s.actors) < 10


def test_words_on_a_bright_face_are_dark(tmp_path):
    def body(self, s):
        s.add("you", "person", at="middle", size="huge", words="You")
        s.add("virus", "virus", at="inside you", size="small", words="Vaccine")
        s.show()

    s = play(tmp_path, "16:9", body).stage
    outside, inside = (sum(s.actors[n].group[1].get_color().to_rgb()) for n in ("you", "virus"))
    assert outside > 2.4 and inside < 0.6


def test_small_things_alone_are_drawn_bigger(tmp_path):
    def body(self, s):
        s.add("atom", "atom", at="middle", size="tiny")
        s.show()
        body.alone = s.actors["atom"].thing.width
        s.add("person", "person", at="right of atom", size="large")
        s.show()

    s = play(tmp_path, "16:9", body).stage
    assert body.alone > 1.5 * s.actors["atom"].thing.width


def test_beside_something_inside_a_building_is_outside(tmp_path):
    def body(self, s):
        s.add("bank", "bank", at="right", size="large", words="The bank")
        s.add("safe", "safe", at="inside bank", size="large")
        s.show()
        s.add("borrower", "person", at="right of safe", words="A borrower")
        s.add("loan", "paper", at="next to borrower", size="small")
        s.show()

    s = play(tmp_path, "16:9", body).stage
    bank, safe, borrower = (box(s.actors[n]) for n in ("bank", "safe", "borrower"))
    assert bank[0] < safe[0] and safe[2] < bank[2] < borrower[0]


def test_words_that_do_not_fit_inside_are_left_out(tmp_path):
    def body(self, s):
        s.add("heart", "heart", at="middle", size="large", words="Heart")
        s.add("blood", "red dots", at="inside heart", size="tiny", words="Blood", count=10)
        s.add("valve", "door", at="inside heart", size="small", words="Valve")
        s.show()
        s.turn("valve", "open door")
        s.shrink("heart")
        s.shrink("heart")

    s = play(tmp_path, "9:16", body).stage
    assert s.actors["valve"].label == "Valve" and s.actors["valve"].quiet and s.actors["blood"].quiet and not s.actors["heart"].quiet


def test_water_that_becomes_ice_is_called_ice(tmp_path):
    def body(self, s):
        s.add("water", "water drop", at="middle", words="Water")
        s.show()
        s.turn("water", "ice")

    assert play(tmp_path, "16:9", body).stage.actors["water"].label == "Ice"


@pytest.mark.parametrize("wish, at, way", [("red arrow", "left", (1, 0)), ("red arrow", "pointing up from sun", (0, 1)), ("arrow down", "middle", (0, -1)), ("blue arrow pointing left", "right", (-1, 0))])
def test_arrows_point_where_they_should(tmp_path, wish, at, way):
    def body(self, s):
        s.add("sun", "sun")
        s.add("arrow", wish, at=at)
        s.show()

    arrow = play(tmp_path, "16:9", body).stage.actors["arrow"].thing
    assert tuple(int(round(x)) for x in arrow.get_unit_vector()[:2]) == way


@pytest.mark.parametrize("one, two, at", [("left", "right of plate", "between plates"), ("left", "right", "between plate and plate 2"), ("right", "left of plate", "in between the plate and the plate 2")])
def test_a_place_between_two_things(tmp_path, one, two, at):
    def body(self, s):
        s.add("plate", "tectonic plate", at=one)
        s.add("plate 2", "tectonic plate", at=two)
        s.show()
        s.add("stress", "red line", at=at, size="small")
        s.show()

    s = play(tmp_path, "16:9", body).stage
    a, b, c = (s.actors[n].thing.get_center()[0] for n in ("plate", "stress", "plate 2"))
    assert min(a, c) < b < max(a, c)


@pytest.mark.parametrize("sun, earth", [("top", "bottom"), ("top", "middle"), ("left", "right"), ("right", "middle")])
def test_moving_between_two_things(tmp_path, sun, earth):
    def body(self, s):
        s.add("sun", "sun", at=sun)
        s.add("earth", "earth", at=earth)
        s.add("moon", "moon", at="right" if sun == "top" else "top", size="small")
        s.show()
        s.move("moon", "between sun and earth")

    s = play(tmp_path, "16:9", body).stage
    axis = 1 if sun == "top" else 0
    a, b, c = (s.actors[n].thing.get_center()[axis] for n in ("sun", "moon", "earth"))
    assert min(a, c) < b < max(a, c)


def test_a_shadow_lies_on_the_earth_and_stays_dark(tmp_path):
    def body(self, s):
        s.add("earth", "earth", size="large")
        s.add("moon", "grey moon", at="left of earth", size="small")
        s.add("dark spot", "black circle", at="on earth", size="small")
        s.add("shadow", "dark grey oval", at="behind moon")
        s.show()

    s = play(tmp_path, "16:9", body).stage
    earth, spot = s.actors["earth"].thing, s.actors["dark spot"].thing
    assert earth.get_bottom()[1] < spot.get_bottom()[1] and spot.get_top()[1] < earth.get_top()[1]
    red, green, blue = s.actors["shadow"].thing.get_color().to_rgb()
    assert max(red, green, blue) - min(red, green, blue) < 0.15


@pytest.mark.parametrize("wish, around, name", [("raised bed", "our school garden", "seedling"), ("bed", "I sleep at night", "bed"), ("pot", "roots in the soil", "potted-plant"), ("pot", "we cook soup", "pot-of-food"),
                                                ("Earth plate", "rock floats", "rock-slab"), ("computer mouse", "click", "computer-mouse"), ("mouse", "the cat", "mouse"), ("earthquake waves", "the ground shakes", "sine-wave"), ("ocean waves", "the beach", "water-wave")])
def test_words_with_two_meanings(wish, around, name):
    from clawkit_words import meant

    assert drawing_for(meant(wish, around)) == name


def test_two_kinds_of_dots_have_two_colours():
    from clawkit.explain import zoom

    seen = {str(m.get_color()) for m in zoom("Blood", "blood drop", "Cells", ["mix"], "red", "Oxygen", "red").family_members_with_points() if type(m).__name__ == "Dot"}
    assert len(seen) == 2


@pytest.mark.parametrize("wish, name", [("blood drop", "drop-of-blood"), ("match head", None), ("human head", "human-head"), ("microwave waves", "sine-wave")])
def test_words_that_were_drawn_wrong(wish, name):
    assert drawing_for(wish) == name


def test_a_wide_drawing_stays_on_its_plate():
    from clawkit.explain import way

    for plate, drawn, _ in way(["Pieces of the Earth", "Bus", "Stone"], ["tectonic plates", "school bus", "stone"])[1]:
        assert (drawn.width ** 2 + drawn.height ** 2) ** 0.5 < plate.width
