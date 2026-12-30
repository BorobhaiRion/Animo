"""3D worlds: Edge draws them, and the scene shows them behind its labels."""

import json
import re
import urllib.error
import urllib.request

import pytest
from generator import changes, director, pipeline, worldplan, worlds
from generator.process import Cancel

STEP = {"say": "The Earth turns around itself once a day.", "look": "the Earth", "names": [{"thing": "Earth", "name": "Our Earth"}], "comment": "Our home!"}
FORM = {"facts": ["The Earth turns once a day."], "see": "The turning Earth.", "fits": "yes", "title": "Day and night", "part": "world", "world": "space", "host": "girl",
        "steps": [STEP, {"say": "The side at the Sun has day.", "look": "day and night", "names": [{"thing": "day", "name": "Day"}, {"thing": "night", "name": "Night"}], "comment": "Lights on!"}]}


def scene(form=FORM) -> str:
    return director.Scene(director.cast(worldplan.build(form))).code()


@pytest.mark.parametrize("name", list(worlds.WORLDS))
def test_every_look_is_complete(name):
    world = worlds.WORLDS[name]
    shader = (worlds.FOLDER / f"{world['shader']}.glsl")
    assert len(world["base"]) + len(world.get("sums", {})) <= 64 and (world["shader"] in ("grains", "model") or shader.is_file())
    for look, what in world["looks"].items():
        assert what["shows"] and set(what.get("set", {})) <= set(world["base"]), look
        assert set(what.get("bodies", {})) <= set(world.get("bodies", [])), look
    spots = (worlds.FOLDER / (f"models/{name}.js" if "model" in world else "spots.js")).read_text("utf-8")
    assert all(re.search(rf"(?<![\w]){re.escape(thing)}(?![\w])", spots) for thing in worldplan.things(name))
    for example in worldplan.EXAMPLES[name]:
        for step in example["answer"]["steps"]:
            assert step["look"] in world["looks"] and all(n["thing"] in worldplan.things(name) for n in step["names"])


def test_the_words_of_a_question_lead_to_a_world():
    found = {"Why is there day and night?": "space", "How do vaccines work?": "blood", "Why does ice float?": "sea", "How does a volcano erupt?": "land", "Why does water boil?": "particles",
             "How do I learn to juggle?": None, "How many planets are there?": None, "What is cloud computing?": None, "How did the film star become famous?": None, "How does a computer virus work?": None, "Why is friendship important?": None}
    assert {q: worldplan.closest(q) for q in found} == found


def test_a_filled_in_form_becomes_a_scene():
    code = scene()
    assert "s.board(world(name='space', looks=['the Earth', 'day and night']" in code and "host='girl'" in code and code.count("s.light_up(") == 2
    same = {**FORM, "steps": [STEP, STEP]}
    assert worldplan.build(same).steps[0]["chart"]["with"]["looks"] == ["the Earth"] * 2  # the camera moves instead
    assert worldplan.build({**FORM, "steps": [STEP]}) is None
    twice = worldplan.build({**FORM, "steps": [STEP, {**FORM["steps"][1], "comment": "our home"}]})
    assert twice.steps[0]["chart"]["with"]["says"] == ["Our home!", ""]
    assert "host" not in worldplan.build({**FORM, "host": ""}).steps[0]["chart"]["with"]


def test_the_first_run_tells_when_the_world_changes(tmp_path):
    found = pipeline.run_worker({"action": "check", "code": scene(), "exact": True, "fps": 30}, tmp_path, 60)
    assert found["ok"], found
    (one, first), (two, second) = found["world"]["moments"]
    assert (first, second) == ("the Earth", "day and night") and 0 < one < two < found["duration"] and found["world"]["name"] == "space"
    assert not found["issues"], found["issues"]


def test_without_3d_the_scene_says_so(tmp_path, monkeypatch):
    def cannot(*_, **__):
        raise worlds.NoWorld("no graphics chip")

    monkeypatch.setattr(worlds, "draw", cannot)
    result = pipeline.run_worker({"action": "render", "code": scene(), "fps": 30, "quality": "480p"}, tmp_path, 60)
    assert not result["ok"] and result["no_world"]


def test_only_the_page_with_the_secret_gets_anything(tmp_path):
    film = worlds._Film(tmp_path / "x.mp4", 4, 4, 30, 2)
    server = worlds._server(film, {"world": {}}, "secret")
    try:
        def ask(path, body=None):
            try:
                with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{server.server_port}{path}", body), timeout=5) as r:
                    return r.status
            except urllib.error.HTTPError as error:
                return error.code
        assert ask("/secret/page") == 200 and ask("/secret/common.glsl") == 200
        assert [ask(p) for p in ("/page", "/wrong/page", "/secret/../generator/worlds.py", "/secret/looks.json", "/secret/..%5C..%5CREADME.glsl")] == [404] * 5
        assert ask("/wrong/picture/0", b"x" * 64) == 404 and film.next == 0
        assert ask("/secret/picture/1", b"x" * 64) == 200 and "missing" in film.problem  # the first one has to come first
    finally:
        server.shutdown()
        server.server_close()
        film.close()


def test_a_real_world_is_drawn_and_every_thing_has_a_place(tmp_path):
    if not worlds.works():
        pytest.skip("This PC cannot draw 3D.")
    made = worlds.draw("particles", [(0, "two kinds mixed")], 160, 90, 10, 0.5, tmp_path, Cancel())
    assert len(made["spots"]) == 5 and all(0 < v < 1 for v in made["spots"][0]["particles"][:2]) and "other particles" in made["spots"][0]
    import av

    pictures = [f.to_ndarray(format="rgb24") for f in av.open(made["file"]).decode(video=0)]
    assert len(pictures) == 5 and pictures[0].std() > 8 and abs(pictures[0].astype(int) - pictures[-1]).mean() > 0.3  # there is something, and it moves


MODELS = [name for name, world in worlds.WORLDS.items() if "model" in world]


def test_the_models_have_everything_they_need():
    assert len(MODELS) >= 8
    for name in MODELS:
        world = worlds.WORLDS[name]
        assert (worlds.FOLDER / f"models/{world['model']}.js").is_file() and world["example"] and world["host"] and re.compile(world["words"]) and re.compile(world["not"])
        assert worldplan.closest(world["example"][0]["question"]) == name  # its own example leads to it
    for file in (worlds.FOLDER / "models").glob("*.js"):
        assert not re.search(r"https?://(?!www\.w3\.org)|Math\.random|Date\.|performance\.now|requestAnimationFrame", file.read_text("utf-8")), file  # nothing from the internet, and always the same film
    assert (worlds.FOLDER / "three/LICENSE").read_text("utf-8").startswith("The MIT License")


@pytest.mark.parametrize("name", MODELS)
def test_every_model_is_drawn(tmp_path, name):
    if not worlds.works():
        pytest.skip("This PC cannot draw 3D.")
    looks = list(worlds.WORLDS[name]["looks"])
    made = worlds.draw(name, [(0.3 * i, look) for i, look in enumerate(looks)], 160, 90, 10, 0.3 * len(looks), tmp_path, Cancel())
    seen = {thing for picture in made["spots"] for thing in picture}
    assert seen <= set(worldplan.things(name)) and len(seen) >= 3
    assert all(0 <= size < 2 for picture in made["spots"] for _, _, size in picture.values())


def test_a_world_video_can_be_changed():
    board = worldplan.build(FORM)
    changer = changes.Changer(board)
    changer.make([{"do": "say", "step": 2, "to": "One side is bright, the other is dark."}, {"do": "title", "to": "Why it gets dark"}])
    assert changer.board.steps[1]["say"] == "One side is bright, the other is dark." and changer.board.title == "Why it gets dark"

    class Model:
        def use(self, _):
            pass

        def chat(self, messages, **options):
            assert options["schema"] == worldplan.schema("space")
            new = {k: v for k, v in FORM.items() if k not in ("part", "world", "host")}
            return type("Reply", (), {"text": json.dumps({**new, "steps": [STEP, {**FORM["steps"][1], "look": "the Sun", "names": []}]})})()

    made = changes.rewrite(Model(), board, "show the sun", "Day and night?", "16:9")
    assert made.steps[0]["chart"]["with"]["looks"] == ["the Earth", "the Sun"] and made.form["host"] == "girl"


def test_the_size_is_the_same_as_in_the_video():
    assert worlds.picture_size("16:9", "480p") == (854, 480) and worlds.picture_size("9:16", "1080p") == (1080, 1920) and worlds.size_for(3840, 2160) == (1920, 1080)
