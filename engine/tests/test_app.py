"""The program window: it ends when people close it, and only then."""

import json

import app
import pytest
import serve


class Window:
    def __init__(self, closes_at):
        self.closes_at, self.now = closes_at, 0

    def poll(self):
        return 0 if self.now >= self.closes_at else None


def seconds_until_the_end(window, questions):
    """``questions`` are the seconds at which a page asks the app something."""
    clock = [0]

    def pause(_):
        clock[0] += 1
        if window:
            window.now = clock[0]
        if clock[0] > 2000:
            raise TimeoutError

    app.wait_until_closed(window, lambda: max([q for q in questions if q <= clock[0]], default=-1), pause)
    return clock[0]


def test_the_app_ends_soon_after_its_window():
    assert 30 < seconds_until_the_end(Window(30), range(0, 30, 3)) <= 36


def test_a_window_that_is_hidden_for_hours_stays_open():
    with pytest.raises(TimeoutError):
        seconds_until_the_end(Window(9999), [0])


def test_a_second_window_keeps_the_app_alive_even_if_it_is_minimised():
    questions = [*range(0, 30, 3), 32, *range(60, 1000, 60)]  # a minimised window only asks once a minute
    assert 960 < seconds_until_the_end(Window(30), questions) < 1200


def test_in_a_normal_browser_the_questions_decide():
    assert 100 < seconds_until_the_end(None, range(0, 100, 3)) < 300


def test_an_open_app_is_found_and_a_dead_one_is_not(tmp_path, monkeypatch):
    monkeypatch.setattr(app, "RUNNING", tmp_path / "running.json")
    assert app.already_running() is None
    server, address = serve.start(type("S", (), {"state": lambda self: {}})())
    app.RUNNING.write_text(json.dumps({"address": address}), "utf-8")
    assert app.already_running() == address
    server.shutdown()
    server.server_close()
    assert app.already_running() is None


def test_the_window_fits_the_screen():
    width, height = map(int, app.window_size().split(","))
    assert 600 < width <= 1320 and 400 < height <= 880
