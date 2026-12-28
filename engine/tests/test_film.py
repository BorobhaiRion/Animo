"""The camera and livelier motion: words stay where they are, nothing in the layout changes, and the camera rests when it should."""

import numpy as np
import pytest
from clawkit import ClawScene, film
from clawkit.layout import regions, set_shape
from manim import Circle, Square, tempconfig

QUICK = {"disable_caching": True, "progress_bar": "none", "verbosity": "ERROR"}


def play(tmp_path, body, shape="16:9", dry=True):
    set_shape(shape, "480p", 5)
    with tempconfig({**QUICK, "dry_run": dry, "media_dir": str(tmp_path)}):
        scene = type("Video", (ClawScene,), {"construct": body})()
        scene.render()
    return scene


def three(s):
    s.add("tree", "tree", at="left", size="large", words="Tree")
    s.add("rabbit", "rabbit", at="right", size="medium", words="Rabbit")
    s.add("cloud", "cloud", at="top", size="medium")
    s.show()


@pytest.mark.parametrize("shape", ["16:9", "9:16", "1:1"])
def test_the_camera_comes_closer_and_steps_back_at_the_end(tmp_path, shape):
    seen = {}

    def construct(self):
        s = self.stage
        three(s)
        self.say("A rabbit.")
        places = {n: a.group.get_center().copy() for n, a in s.actors.items()}
        s.glow("rabbit")
        seen["close"] = self.view.close
        seen["still"] = all(np.allclose(places[n], a.group.get_center(), atol=0.02) for n, a in s.actors.items())
        s.glow("rabbit")
        seen["again"] = self.view.close

    scene = play(tmp_path, construct, shape)
    assert 1.1 < seen["close"] <= film.CLOSEST and seen["still"]  # only the view has changed
    assert seen["again"] == pytest.approx(seen["close"], abs=0.02) and scene.view.whole


def test_it_does_not_go_in_and_out_for_the_same_thing(tmp_path):
    close = []

    def construct(self):
        s = self.stage
        three(s)
        for one, other in (("tree", "cloud"), ("tree", "rabbit"), ("tree", "cloud")):
            self.next_step()
            self.say("Something goes over.")
            s.flow(one, other, "red dots")
            close.append(self.view.close)

    play(tmp_path, construct)
    assert close[2] < 1.1


def test_words_stay_in_place_while_the_picture_comes_closer():
    set_shape("16:9", "480p")
    camera, thing, words = film.FilmCamera(), Circle().shift([2, 1, 0]), Square()
    camera.view = film.View()
    words.claw_fixed = True
    middle = regions()["main"].center
    camera.view.centre, camera.view.close = np.array([2.0, 1.0]), 1.5
    drawn = camera.transform_points_pre_display(thing, thing.points)
    assert np.allclose(drawn[:, :2].min(0) + drawn[:, :2].max(0), 2 * middle[:2], atol=0.01) and np.ptp(drawn[:, 0]) == pytest.approx(3, abs=0.01)
    assert np.allclose(camera.transform_points_pre_display(words, words.points), words.points)
    assert thing.get_center()[0] == pytest.approx(2)  # the thing itself has not moved


def test_title_and_caption_can_be_read_when_something_large_comes_close(tmp_path):
    """The rows of the caption have to look the same, whether the camera is close or not."""
    rows = []

    def construct(self):
        self.title("A title")
        big = Square(side_length=5, fill_opacity=1).move_to(regions()["main"].center)
        self.say("Everybody can read this.")
        self.add(big)
        for close in (1.0, 1.7):
            self.view.close = close
            self.renderer.update_frame(self)
            frame = self.renderer.get_frame()
            rows.append(frame[int(frame.shape[0] * 0.9):, :, :3].astype(int))
        self.view.rest()

    play(tmp_path, construct, dry=False)
    changed = np.abs(rows[0] - rows[1]).max(axis=2) > 60
    assert changed.mean() < 0.004  # some stars behind it have moved


def test_a_circle_flows_into_a_square_and_a_cloud_becomes_the_sun(tmp_path):
    def construct(self):
        s = self.stage
        three(s)
        s.add("ball", "red circle", at="middle", size="small")
        s.show()
        s.turn("ball", "blue square")
        s.turn("cloud", "sun")
        assert all(a.group in self.mobjects for a in s.actors.values()) and self.view not in s.actors.values()
        assert len([m for m in self._drawn()]) == 4, self._drawn()

    play(tmp_path, construct)


def test_a_rabbit_hops_and_ends_where_it_belongs(tmp_path):
    high = []

    def construct(self):
        s = self.stage
        three(s)
        rabbit = s.actors["rabbit"]
        goal, keep = [], film.Travel.interpolate_mobject

        def watch(self_, alpha):
            keep(self_, alpha)
            high.append(self_.mobject.get_center()[1])

        film.Travel.interpolate_mobject = watch
        try:
            s.move("rabbit", "right of tree")
        finally:
            film.Travel.interpolate_mobject = keep
        goal.append(rabbit.group.get_center()[1])
        assert max(high) > goal[0] + 0.3 and high[-1] == pytest.approx(goal[0], abs=0.02)

    play(tmp_path, construct)


def test_tables_are_read_without_a_moving_camera(tmp_path):
    from clawkit import table

    def construct(self):
        s = self.stage
        s.board(table(["Name", "Age"], [["Ana", 7], ["Ben", 9]]))
        assert not s.can_drift()

    assert play(tmp_path, construct).view.whole


@pytest.mark.parametrize("shape", ["16:9", "9:16"])
def test_the_camera_travels_along_a_way_and_shows_every_name(tmp_path, shape):
    from clawkit import way

    seen = []

    def construct(self):
        s = self.stage
        board = s.board(way(names=["Light", "Mirror", "Eye"], draws=["light bulb", "mirror", "eye"], carries=["Light ray", "Reflected light"]))
        for n in range(3):
            self.next_step()
            self.say("One step further.")
            s.light_up(str(n))
            seen.append((self.view.close, self.view.centre.copy()))
            assert self.film.sees([board[1][n]])

    play(tmp_path, construct, shape)
    assert all(close > 1.15 for close, _ in seen) and np.linalg.norm(seen[2][1] - seen[1][1]) > 0.8
