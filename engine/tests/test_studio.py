"""The app service: projects survive restarts, errors are readable, strangers are refused."""

import http.client
import json
import time
from dataclasses import asdict
from pathlib import Path
from urllib.parse import urlparse

import pytest
import serve
from generator import director
from generator import studio as studio_module
from generator.pipeline import Attempt, Result
from generator.process import Cancelled
from generator.studio import Studio, UserError

CODE = 'from clawkit import *\nclass Video(ClawScene):\n    def construct(self):\n        self.title("Hello")\n'


@pytest.fixture
def studio(tmp_path, monkeypatch):
    monkeypatch.setattr(studio_module.models, "is_installed", lambda m: True)
    monkeypatch.setattr(Studio, "_ready_model", lambda self: type("M", (), {"id": "fake"})())
    monkeypatch.setattr(Studio, "_has_helper", lambda self: False)  # the team has its own tests below
    monkeypatch.setattr(studio_module.team.Team, "read", lambda self, *_: None)

    def worker(job, work, limit, cancel=None):
        work.mkdir(parents=True, exist_ok=True)
        (work / "v.mp4").write_bytes(b"0123456789")
        return {"ok": "BROKEN" not in job["code"], "error": "Line 4: bad", "issues": [], "duration": 9, "video": str(work / "v.mp4")}

    def fake_make(model, prompt, out, method="kit", *, cancel, on_step, on_plan, **options):
        if "slow" in prompt:
            while True:
                cancel.check()
                time.sleep(0.01)
        if "impossible" in prompt:
            return Result("kit", "fake", [Attempt("x", error="Line 1: bad")], 0, None, 0, 1)
        on_plan(["First", "Second"])
        return Result("kit", "fake", [Attempt(CODE, ok=True, duration=9)], 0, worker({"code": CODE}, out / "render", 1)["video"], 1, 1)

    monkeypatch.setattr(studio_module, "run_worker", worker)
    monkeypatch.setattr(studio_module, "make_video", fake_make)
    monkeypatch.setattr(studio_module.files, "documents_folder", lambda: tmp_path / "Documents")
    return Studio(tmp_path / "app")


def finish(studio, project):
    deadline = time.monotonic() + 5
    while studio.state()["job"] and time.monotonic() < deadline:
        time.sleep(0.01)
    return studio.project(project)["versions"][-1]


def test_a_prompt_becomes_a_video_with_its_plan(studio):
    version = finish(studio, project := studio.create("Explain a circle", "9:16"))
    assert version["status"] == "done" and version["plan"] == ["First", "Second"] and version["shape"] == "9:16"
    assert studio.video(project, "v1").read_bytes() == b"0123456789"


def test_changes_keep_every_older_version(studio):
    project = studio.create("Explain a circle")
    finish(studio, project)
    studio.add_version(project, "words", changes={"0": "Bye"})
    assert finish(studio, project)["texts"][0]["text"] == "Bye"
    studio.add_version(project, "ratio", shape="1:1")
    assert finish(studio, project)["shape"] == "1:1"
    studio.add_version(project, "change", text="make it red")
    finish(studio, project)
    versions = studio.project(project)["versions"]
    assert [v["kind"] for v in versions] == ["new", "words", "ratio", "change"]
    assert all(studio.video(project, v["id"]).exists() for v in versions)
    assert versions[1]["plan"] == ["First", "Second"]


def test_failure_gives_advice_and_keeps_the_details(studio):
    version = finish(studio, studio.create("something impossible"))
    assert version["status"] == "failed" and "Try again" in version["message"] and version["details"] == "Line 1: bad"


def test_stop_works_and_the_next_video_can_start(studio):
    project = studio.create("a slow one")
    studio.stop()
    assert finish(studio, project)["status"] == "stopped"
    assert finish(studio, studio.create("another one"))["status"] == "done"


def test_more_ideas_wait_in_a_line(studio):
    first, second, third = studio.create("slow one"), studio.create("Explain a circle"), studio.create("Explain a square")
    state = studio.state()
    assert state["job"]["project"] == first and state["waiting"] == [second, third]
    assert studio.project(second)["versions"][-1]["status"] == "waiting"
    with pytest.raises(UserError, match="already making a video"):
        studio.add_version(second, "retry")
    studio.rename(second, "My circle")  # changes while waiting are kept
    studio.stop(third)
    assert studio.project(third)["versions"][-1]["status"] == "stopped" and studio.state()["job"]["project"] == first
    studio.stop(second + "x")  # somebody else's stop does nothing
    studio.stop(first)
    deadline = time.monotonic() + 5
    while studio.state()["job"] and time.monotonic() < deadline:
        time.sleep(0.01)
    assert studio.project(second)["versions"][-1]["status"] == "done" and studio.project(second)["title"] == "My circle"
    assert studio.project(first)["versions"][-1]["status"] == "stopped" and studio.state()["waiting"] == []


def test_waiting_ideas_are_marked_after_a_restart(studio, tmp_path):
    first, second = studio.create("slow one"), studio.create("Explain a circle")
    again = Studio(tmp_path / "app")
    assert [again.project(p)["versions"][-1]["status"] for p in (first, second)] == ["stopped", "stopped"]
    studio.close()


def test_unfinished_work_is_marked_after_a_restart(studio, tmp_path):
    project = studio.create("a slow one")
    again = Studio(tmp_path / "app")
    assert again.project(project)["versions"][0]["status"] == "stopped"
    studio.stop()


@pytest.mark.parametrize("prompt, shape", [("hi", "16:9"), ("x" * 601, "16:9"), ("Explain a circle", "99:1")])
def test_bad_input_is_explained(studio, prompt, shape):
    with pytest.raises(ValueError):
        studio.create(prompt, shape)
    assert studio.state()["projects"] == [] and studio.state()["job"] is None


@pytest.fixture
def web(studio):
    server, address = serve.start(studio)
    url = urlparse(address)
    key = url.query.split("=")[1]

    def call(method, path, body=None, **headers):
        c = http.client.HTTPConnection(url.hostname, url.port, timeout=5)
        head = {"X-Claw-Key": key, **({"Content-Type": "application/json"} if body is not None else {}), **headers}
        c.request(method, path, json.dumps(body) if body is not None else None, {k: v for k, v in head.items() if v is not None})
        r = c.getresponse()
        return r.status, r.read(), r

    yield call
    server.shutdown()


@pytest.mark.parametrize("headers", [
    {"X-Claw-Key": None}, {"X-Claw-Key": "wrong"}, {"Host": "evil.example"}, {"Origin": "https://evil.example"},
])
def test_other_websites_and_programs_are_refused(web, headers):
    assert web("GET", "/api/state", **headers)[0] == 403
    assert web("POST", "/api/projects", {"prompt": "Explain a circle"}, **headers)[0] == 403


def test_errors_reach_the_page_as_text(web):
    status, body, _ = web("POST", "/api/projects", {"prompt": "hi"})
    assert status == 400 and "Describe what" in json.loads(body)["error"]


def test_video_parts_and_path_tricks(web, studio):
    project = json.loads(web("POST", "/api/projects", {"prompt": "Explain a circle"})[1])["id"]
    finish(studio, project)
    status, body, response = web("GET", f"/videos/{project}/v1", Range="bytes=2-4")
    assert (status, body, response.getheader("Content-Range")) == (206, b"234", "bytes 2-4/10")
    mark = response.getheader("ETag")  # what the window has already is not sent again, until it changes
    assert mark and web("GET", f"/videos/{project}/v1", **{"If-None-Match": mark})[:2] == (304, b"")
    assert web("GET", f"/videos/{project}/v1", **{"If-None-Match": '"old"'})[0] == 200
    for path in ("/videos/x/../../settings.json", f"/videos/{project}/v1/..%2Fproject.json", "/videos/nope/v1"):
        assert b"versions" not in web("GET", path)[1]


def test_a_project_is_a_folder_with_its_videos_in_output(studio, tmp_path):
    project = studio.create('What is "AC/DC"? A: current')
    finish(studio, project)
    folder = tmp_path / "Documents/Manim-Claw/What is AC DC A current"
    assert studio.project(project)["folder"] == str(folder)
    assert [f.name for f in (folder / "output").iterdir()] == ["What is AC DC A current - version 1.mp4"]
    assert "ClawScene" in (folder / "versions/v1/scene.py").read_text("utf-8")
    assert studio.save(project, "v1", "1080p", 60)["name"] == "What is AC DC A current - version 1 - 1080p 60 fps.mp4"
    assert len(list((folder / "output").iterdir())) == 2 and not list((tmp_path / "app/work").glob("*"))


def test_the_user_chooses_the_place_and_the_name(studio, tmp_path):
    studio.set_place(tmp_path / "USB stick")
    first = studio.create("Explain a circle", name="School: lesson 1")
    finish(studio, first)
    second = studio.create("Explain a circle", name="School: lesson 1")
    finish(studio, second)
    assert sorted(f.name for f in (tmp_path / "USB stick").iterdir()) == ["School lesson 1", "School lesson 1 (2)"]


def test_a_moved_project_can_be_opened_again(studio, tmp_path):
    project = studio.create("Explain a circle")
    finish(studio, project)
    old = Path(studio.project(project)["folder"])
    new = tmp_path / "Somewhere else"
    old.rename(new)
    assert studio.state()["projects"][0]["missing"]
    with pytest.raises(UserError, match="Open a project"):
        studio.project(project)
    assert studio.open_project(new) == project and studio.video(project, "v1").exists()
    with pytest.raises(UserError, match="isn't a Manim-Claw project"):
        studio.open_project(tmp_path)


@pytest.mark.parametrize("quality", ["480p", "720p", "1080p"])
def test_the_chosen_quality_is_used_for_every_version(studio, quality, monkeypatch):
    used = []
    worker = studio_module.run_worker
    monkeypatch.setattr(studio_module, "run_worker", lambda job, *a, **k: used.append(job.get("quality")) or worker(job, *a, **k))
    project = studio.create("Explain a circle", quality=quality)
    assert finish(studio, project)["quality"] == quality
    studio.add_version(project, "ratio", shape="1:1")
    finish(studio, project)
    assert used[-1] == quality
    with pytest.raises(UserError, match="low, medium or high"):
        studio.create("Explain a circle", quality="8k")


def test_removing_a_project_keeps_every_file(studio):
    project = studio.create("Explain a circle")
    finish(studio, project)
    folder = Path(studio.project(project)["folder"])
    studio.forget(project)
    assert studio.state()["projects"] == [] and len(list(folder.glob("output/*.mp4"))) == 1


def test_a_video_deleted_by_the_user_is_explained(studio):
    project = studio.create("Explain a circle")
    finish(studio, project)
    studio.video(project, "v1").unlink()
    version = studio.project(project)["versions"][0]
    assert version["video"] is None and "moved or deleted" in version["message"]


def test_a_place_that_cannot_be_used_is_refused(studio, tmp_path):
    (tmp_path / "file").write_text("x")
    with pytest.raises(UserError, match="doesn't allow"):
        studio.set_place(tmp_path / "file")


@pytest.mark.parametrize("title, name", [("CON", "Video CON"), ("...", "Video"), ("Größe & π", "Größe & π"), ("x" * 200, "x" * 60)])
def test_folder_names_are_valid_on_windows(title, name):
    from generator.files import safe_name

    assert safe_name(title) == name


def test_cancelled_is_not_an_error():
    assert issubclass(Cancelled, Exception) and not issubclass(Cancelled, ValueError)


def png(width=8, height=8):
    import base64
    import io

    from PIL import Image
    file = io.BytesIO()
    Image.new("RGB", (width, height), "red").save(file, "PNG")
    return "data:image/png;base64," + base64.b64encode(file.getvalue()).decode()


def test_pictures_are_stored_in_the_project_and_reach_the_engine(studio, monkeypatch):
    seen = []
    make = studio_module.make_video
    monkeypatch.setattr(studio_module, "make_video", lambda *a, **k: seen.append(k["pictures"]) or make(*a, **k))
    project = studio.create("me waving", pictures=[{"name": " Me ", "use": "head", "data": png()}, {"name": "../logo", "use": "x", "data": png()}])
    finish(studio, project)
    folder = Path(studio.project(project)["folder"])
    assert [(p["name"], p["use"]) for p in seen[0]] == [("Me", "head"), ("logo", "picture")]
    assert all(p["path"].parent == folder.resolve() / "pictures" and p["path"].exists() for p in seen[0])
    studio.add_picture(project, {"name": "friend", "use": "head", "data": png()})
    assert [p["name"] for p in studio.project(project)["pictures"]] == ["Me", "logo", "friend"]
    assert studio.picture(project, 2).name == "friend.png"
    (folder / "pictures/friend.png").unlink()
    with pytest.raises(UserError, match="friend is missing"):
        studio.picture(project, 0)


@pytest.mark.parametrize("pictures, message", [
    ([{"name": "", "data": "x"}], "short name"), ([{"name": "a", "data": "not a picture"}], "JPG or PNG"),
    ([{"name": "a", "data": "data:image/png;base64,R0lGODlhAQABAAAAACw="}], "JPG or PNG"), ([{"name": "big", "data": None}], "JPG or PNG"),
    ([{"name": "Me", "data": None}, {"name": "me", "data": None}], "JPG or PNG|already a picture"),
])
def test_bad_pictures_are_refused_before_anything_is_created(studio, pictures, message):
    with pytest.raises(UserError, match=message):
        studio.create("me waving", pictures=pictures)
    assert studio.state()["projects"] == []


def test_a_project_file_cannot_point_outside_its_folder(studio):
    project = studio.create("me waving", pictures=[{"name": "me", "use": "head", "data": png()}])
    finish(studio, project)
    file = Path(studio.project(project)["folder"]) / "project.json"
    data = json.loads(file.read_text("utf-8"))
    data["pictures"][0]["file"] = "../../app/settings.json"
    file.write_text(json.dumps(data), "utf-8")
    with pytest.raises(UserError, match="missing"):
        studio.picture(project, 0)


def test_two_open_apps_do_not_lock_each_other_out(studio):
    servers = [serve.start(studio) for _ in range(2)]
    jar = []
    for _, address in servers:
        url = urlparse(address)
        c = http.client.HTTPConnection(url.hostname, url.port, timeout=5)
        c.request("GET", f"/?{url.query}")
        jar.append(c.getresponse().getheader("Set-Cookie").split(";")[0])
    for server, address in servers:
        url = urlparse(address)
        c = http.client.HTTPConnection(url.hostname, url.port, timeout=5)
        c.request("GET", "/api/state", headers={"Cookie": "; ".join(jar)})
        assert c.getresponse().status == 200
        server.shutdown()


def test_the_storyboard_can_be_changed_before_the_video(studio, monkeypatch):
    monkeypatch.setattr(studio_module, "write_plan", lambda *a, on_plan, **k: on_plan(["One"]) or ["One", "Two"])
    seen, make = [], studio_module.make_video
    monkeypatch.setattr(studio_module, "make_video", lambda *a, **k: seen.append(k["plan"]) or make(*a, **k))
    project = studio.create("Explain a circle", check_plan=True)
    version = finish(studio, project)
    assert version["status"] == "plan" and version["plan"] == ["One", "Two"] and not seen
    with pytest.raises(UserError, match="at least one step"):
        studio.continue_plan(project, "v1", ["  "])
    studio.continue_plan(project, "v1", ["My  own step", "", "Two"])
    version = finish(studio, project)
    assert version["status"] == "done" and version["id"] == "v1" and seen == [["My own step", "Two"]]
    assert len(studio.project(project)["versions"]) == 1
    studio.add_version(project, "retry")
    finish(studio, project)
    assert seen[-1] == ["My own step", "Two"]  # trying again keeps the corrected storyboard


def test_style_and_voice_make_new_versions_without_the_model(studio, monkeypatch):
    jobs, worker = [], studio_module.run_worker
    monkeypatch.setattr(studio_module, "run_worker", lambda job, *a, **k: jobs.append(job) or {**worker(job, *a, **k), "said": [{"line": 4, "kind": "say", "text": "Hi", "start": 1.0}]})
    monkeypatch.setattr(studio_module, "add_voice", lambda said, voice, *a, **k: ([{"file": voice, "seconds": 1}], None) if voice else ([], None))
    monkeypatch.setattr(studio_module.voice, "is_installed", lambda: True)
    project = studio.create("Explain a circle", style="chalkboard")
    finish(studio, project)
    studio.add_version(project, "style", style="paper")
    assert finish(studio, project)["style"] == "paper" and jobs[-1]["style"] == "paper"
    studio.add_version(project, "voice", voice="bf_emma")
    version = finish(studio, project)
    assert (version["request"], version["style"], jobs[-1]["speech"][0]["file"]) == ("Read it aloud with Emma", "paper", "bf_emma")
    studio.add_version(project, "ratio", shape="1:1")
    assert finish(studio, project)["voice"] == "bf_emma"  # a new ratio keeps the voice and the style
    name = studio.subtitles(project, version["id"])["name"]
    assert "Hi" in (Path(studio.project(project)["folder"]) / "output" / name).read_text("utf-8")
    for bad in ({"kind": "style", "style": "neon"}, {"kind": "voice", "voice": "nobody"}):
        with pytest.raises(UserError, match="from the list"):
            studio.add_version(project, bad.pop("kind"), **bad)


def test_the_whole_look_changes_in_one_version(studio, monkeypatch):
    monkeypatch.setattr(studio_module.voice, "is_installed", lambda: True)
    monkeypatch.setattr(studio_module, "add_voice", lambda *a, **k: ([], None))
    project = studio.create("Explain a circle", speaker="bf_emma")
    finish(studio, project)
    studio.add_version(project, "look", shape="9:16", style="paper", voice=None)
    version = finish(studio, project)
    assert (version["shape"], version["style"], version["voice"]) == ("9:16", "paper", "bf_emma")
    assert version["request"] == "Change the ratio to 9:16 and change the style to paper"
    studio.add_version(project, "look", voice="")
    assert (version := finish(studio, project))["voice"] == "" and version["request"] == "Take the voice out"
    with pytest.raises(UserError, match="Nothing was changed"):
        studio.add_version(project, "look")


def test_new_videos_start_with_the_saved_defaults(studio, tmp_path):
    assert studio.settings()["defaults"]["shape"] == "16:9"
    studio.set_defaults({"shape": "9:16", "theme": "light", "check_plan": True, "unknown": 1})
    again = Studio(tmp_path / "app").settings()["defaults"]
    assert (again["shape"], again["theme"], again["check_plan"], again["quality"], "unknown" in again) == ("9:16", "light", True, "720p", False)
    for bad in ({"theme": "pink"}, {"seconds": 7}, {"style": "neon"}, {"quality": "8k"}):
        with pytest.raises(UserError):
            studio.set_defaults(bad)
    assert studio.settings()["defaults"] == again


def test_a_project_can_be_renamed(studio):
    project = studio.create("Explain a circle")
    folder = (finish(studio, project), studio.project(project)["folder"])[1]
    studio.rename(project, "  My   circle ")
    assert studio.state()["projects"][0]["title"] == "My circle" and studio.project(project)["folder"] == folder
    with pytest.raises(UserError, match="Write a name"):
        studio.rename(project, " ")


def test_lists_show_a_still_of_the_video(web, studio, monkeypatch):
    worker = studio_module.make_video

    def with_still(*a, **k):
        result = worker(*a, **k)
        Path(result.video).with_suffix(".jpg").write_bytes(b"still")
        return result

    monkeypatch.setattr(studio_module, "make_video", with_still)
    project = studio.create("Explain a circle")
    finish(studio, project)
    assert studio.state()["projects"][0]["poster"] == "v1"
    assert web("GET", f"/posters/{project}/v1")[1] == b"still"
    assert web("GET", f"/posters/{project}/v2")[0] == 400


def test_a_voice_has_to_be_downloaded_first(studio, monkeypatch):
    monkeypatch.setattr(studio_module.voice, "is_installed", lambda: False)
    with pytest.raises(UserError, match="Download the voice first"):
        studio.create("Explain a circle", speaker="af_heart")
    assert studio.state()["voice"]["installed"] is False and studio.state()["projects"] == []


def test_the_team_makes_the_video_if_its_helper_is_there(studio, monkeypatch):
    from generator import planner, team

    board = planner.Storyboard("Rain", [{"say": "A cloud"}, {"say": "Rain"}])
    asked, made, ways = [], [], []
    monkeypatch.setattr(Studio, "_has_helper", lambda self: True)
    monkeypatch.setattr(team.Team, "plan", lambda self, prompt, extra="", **k: asked.append(extra) or board)

    def fake_team(crew, prompt, out, board=None, on_plan=None, **options):
        made.append(board)
        ways.append(options["two"])
        if "no plan" in prompt:
            raise ValueError("no plan")
        on_plan(["A cloud", "Rain"])
        return Result("team", "fake", [Attempt(CODE, ok=True, duration=9)], 0, studio_module.run_worker({"code": CODE}, out / "render", 1)["video"], 1, 1)

    monkeypatch.setattr(team, "make_video", fake_team)
    version = finish(studio, project := studio.create("Why does it rain?"))
    assert (version["status"], version["mode"], version["plan"]) == ("done", "thorough", ["A cloud", "Rain"]) and made == [None]
    # the storyboard check: the plan waits, and a changed step is planned again
    version = finish(studio, project := studio.create("Why does it rain?", check_plan=True))
    assert version["status"] == "plan" and version["plan"] == ["A cloud", "Rain"]
    studio.continue_plan(project, "v1", ["A cloud", "Rain"])
    assert finish(studio, project)["status"] == "done" and made[-1] == board and len(asked) == 1
    studio.add_version(project, "retry")
    assert finish(studio, project)["status"] == "done" and made[-1] == board
    project = studio.create("Why does it rain?", check_plan=True)
    finish(studio, project)
    studio.continue_plan(project, "v1", ["A cloud", "Snow"])
    finish(studio, project)
    assert "2. Snow" in asked[-1]
    # if the team fails, the fast way still makes a video
    assert finish(studio, studio.create("no plan for this"))["mode"] == "fast"
    assert finish(studio, studio.create("Why does it rain?", mode="fast"))["mode"] == "fast"
    assert finish(studio, studio.create("Why does it rain?", mode="best"))["mode"] == "best" and ways[-1] and not any(ways[:-1])
    with pytest.raises(UserError, match="best of two"):
        studio.create("Why does it rain?", mode="slow")


def test_labels_on_the_stage_can_be_edited():
    from generator.texts import list_texts, replace_texts

    code = "s.add('sea', 'blue pool', at='bottom', words='Sea')\nself.say('Hello.')\n"
    assert [(t["kind"], t["text"]) for t in list_texts(code)] == [("Label", "Sea"), ("Caption", "Hello.")]
    assert "words='Ocean'" in replace_texts(code, {0: "Ocean"}) and "'sea', 'blue pool'" in replace_texts(code, {0: "Ocean"})


def test_the_step_and_the_storyboard_on_the_screen_are_current(studio):
    studio._job = {"stage": "Planning the video", "plan": ["One", "Two", "Three"]}
    studio._loading(True)
    assert studio._job["stage"] == "Getting the AI ready"
    studio._loading(False)
    assert studio._job == {"stage": "Planning the video", "plan": ["One", "Two", "Three"]}
    studio._plan(["One"])  # a model that starts again does not make the text jump
    assert len(studio._job["plan"]) == 3
    studio._whole_plan(["One", "Better"])
    assert studio._job["plan"] == ["One", "Better"]
    studio._job = None
    studio._loading(False)
    studio._whole_plan(["nobody"])


def test_the_program_makes_exactly_the_change_that_was_meant(studio, monkeypatch):
    from generator import changes, planner, team

    def board(draw):
        thing = {"name": "virus", "draw": draw, "at": "left", "size": "medium", "words": "Virus", "count": 1}
        return planner.Storyboard("Vaccines", [{"new": [thing], "chart": None, "say": "This is a virus.", "happens": []}])

    asked, prompts = [], []
    wishes = [changes.Wish(edits=[{"do": "draw", "what": "virus", "to": "red virus"}]), changes.Wish(again=True), changes.Wish(["slower"])]
    monkeypatch.setattr(Studio, "_has_helper", lambda self: True)
    monkeypatch.setattr(team.Team, "director", lambda self, start=None: "model")
    monkeypatch.setattr(changes, "understand", lambda model, old, text, cancel: asked.append((old, text)) or wishes.pop(0))

    def fake_team(crew, prompt, out, board=None, **options):
        prompts.append((prompt, crew.must))
        code = director.Scene(board or first_plan).code()
        video = studio_module.run_worker({"code": code}, out / "render", 1)["video"]
        return Result("team", "fake", [Attempt(code, ok=True, duration=9)], 0, video, 1, 1, board=asdict(board or first_plan))

    first_plan = board("virus")
    monkeypatch.setattr(team, "make_video", fake_team)
    project = studio.create("How do vaccines work?")
    assert "made" in finish(studio, project)
    studio.add_version(project, "words", changes={"1": "Germ"})
    words = finish(studio, project)
    changed = [n["words"] for s in words["made"]["steps"] for n in s["new"]] + [s["say"] for s in words["made"]["steps"]]
    assert "Germ" in changed and "'Germ'" in words["code"]
    studio.add_version(project, "change", text="make the virus red")
    version = finish(studio, project)
    assert version["status"] == "done" and "'red virus'" in version["code"] and asked[0][1] == "make the virus red" and asked[0][0].steps == words["made"]["steps"]
    assert version["did"] == ["virus: now a red virus"]
    # somebody who is not happy with the idea gets a new plan, and the AI hears why
    studio.add_version(project, "change", text="but how does the needle help the body")
    version = finish(studio, project)
    assert version["did"] == ["a completely new plan"] and "how does the needle help" in prompts[-1][0]
    # clear words about the whole video need no plan and no AI
    count = len(prompts)
    studio.add_version(project, "change", text="make it slower and without labels")
    version = finish(studio, project)
    assert "self.pace(1.35)" in version["code"] and "self.labels(False)" in version["code"] and len(prompts) == count and len(asked) == 2
    studio.add_version(project, "change", text="faster please")
    assert finish(studio, project)["code"].count("self.pace(") == 1


def test_fun_and_educational_can_be_switched(studio, monkeypatch):
    seen = []
    monkeypatch.setattr(Studio, "_has_helper", lambda self: True)
    monkeypatch.setattr(Studio, "_write_cartoon", lambda self, project, version, out, cancel, extra="": seen.append((version["kind"], version["style"])) or version.update(status="done", code=CODE) or True)
    project = studio.create("Why is the sky blue?", tone="fun", style="cartoon")
    assert finish(studio, project)["tone"] == "fun" and seen == [("new", "cartoon")]
    with pytest.raises(UserError, match="educational or fun"):
        studio.create("Why is the sky blue?", tone="angry")


def test_the_code_of_a_video_can_be_saved_and_a_changed_file_is_kept(studio):
    project = studio.create("Explain a circle", shape="9:16")
    version = finish(studio, project)
    folder = Path(studio.project(project)["folder"]) / "output"
    name = studio.code(project, version["id"])["name"]
    text = (folder / name).read_text("utf-8")
    assert name == Path(version["video"]).stem + ".py" and "render.py" in text and "# shape: 9:16\n" in text and "ClawScene" in text
    compile(text, name, "exec")
    assert studio.code(project, version["id"])["name"] == name  # the same again needs no second file
    (folder / name).write_text(text + "# mine", "utf-8")
    assert studio.code(project, version["id"])["name"] == name.replace(".py", " (2).py")
    assert (folder / name).read_text("utf-8").endswith("# mine")
    with pytest.raises(UserError):
        studio.code(project, "v99")


def test_unclear_ideas_are_asked_about_first(studio, web, monkeypatch):
    from generator import planner, reader, team

    question = {"question": "Which bank?", "answers": ["The river", "The money"]}
    told, briefs, ideas = [], [], []

    def read(self, prompt, answers=None, pictures=None, cancel=None):
        told.append(answers)
        return reader.Brief("Explain the river bank" if answers else "Explain banks", questions=[] if answers or "clear" in prompt else [question])

    def fake_team(crew, prompt, out, brief=None, on_plan=None, **options):
        briefs.append(brief)
        ideas.append(prompt)
        on_plan(["A river"])
        return Result("team", "fake", [Attempt(CODE, ok=True, duration=9)], 0, studio_module.run_worker({"code": CODE}, out / "render", 1)["video"], 1, 1)

    monkeypatch.setattr(Studio, "_has_helper", lambda self: True)
    monkeypatch.setattr(team.Team, "read", read)
    monkeypatch.setattr(team, "make_video", fake_team)
    version = finish(studio, project := studio.create("Explain banks"))
    assert version["status"] == "questions" and version["questions"] == [question] and briefs == []
    assert web("POST", f"/api/projects/{project}/answers", {"version": "v1", "answers": ["The river"]})[0] == 200
    version = finish(studio, project)
    assert version["status"] == "done" and told == [None]  # the answer goes to the planner in the user's own words
    assert ideas[-1] == "Explain banks\nThe user was asked, and answered:\n- Which bank? The river"
    assert version["answers"][0]["answer"] == "The river" and len(studio.project(project)["versions"]) == 1
    with pytest.raises(UserError, match="answered already"):
        studio.answer(project, "v1", ["The money"])
    studio.add_version(project, "retry")  # the answer stays, so nothing is asked twice
    assert finish(studio, project)["status"] == "done" and ideas[-1].endswith("The river")
    # "Decide for me" goes on with the first understanding
    finish(studio, project := studio.create("Explain banks"))
    studio.answer(project, "v1", [])
    assert finish(studio, project)["status"] == "done" and briefs[-1].wants == "Explain banks" and briefs[-1].questions == []
    # nothing is asked if it is clear, or if the user does not want questions
    assert finish(studio, studio.create("Explain clear banks"))["status"] == "done"
    studio.set_defaults({"ask": False})
    count = len(told)
    assert finish(studio, studio.create("Explain banks"))["status"] == "done" and len(told) == count
    # another model for a step needs the strict brief, with the answers in it
    monkeypatch.setattr(Studio, "_crew", lambda self, project=None: team.Team(None, "x", builder="y"))
    studio.set_defaults({"ask": True})
    finish(studio, project := studio.create("Explain banks"))
    studio.answer(project, "v1", ["The river"])
    assert finish(studio, project)["status"] == "done" and briefs[-1].wants == "Explain the river bank" and told[-1][0]["answer"] == "The river"


def test_a_video_about_a_file(studio, monkeypatch):
    from generator import team

    made = []
    monkeypatch.setattr(Studio, "_has_helper", lambda self: True)

    def fake_team(crew, prompt, out, board=None, review=True, on_plan=None, **options):
        made.append((board, review))
        on_plan(board.lines())
        return Result("team", "fake", [Attempt(CODE, ok=True, duration=9)], 0, studio_module.run_worker({"code": CODE}, out / "render", 1)["video"], 1, 1)

    monkeypatch.setattr(team, "make_video", fake_team)
    monkeypatch.setattr(team.Team, "plan", lambda *a, **k: pytest.fail("the AI has nothing to do with a table"))
    file = {"name": "votes.csv", "text": "Name,Votes\nAnna,12\nBen,7\nCleo,15"}
    assert studio.look_into(file)["ideas"] == [{"text": "Show the table “votes”", "kind": "bars"}]
    project = studio.create("", document=file)
    version = finish(studio, project)
    assert version["status"] == "done" and made[0][1] is False and "Cleo has the most votes, with 15" in version["plan"][2]
    assert (studio._path(project) / "document.csv").read_text("utf-8") == file["text"]
    for text in ("", "Hello", "x" * 400_000):
        with pytest.raises(UserError):
            studio.create("Explain this", document={"name": "a.md", "text": text})


def test_an_opinion_is_kept_used_and_can_be_taken_back(studio):
    project = studio.create("Explain our garden plan")
    finish(studio, project)
    row = {"kind": "show", "part": "way", "with": {"names": ["Garden beds", "Class duty"], "draws": ["seedling", "school bus"], "travels": False, "link": False}}
    saved = studio._load(project)
    saved["versions"][0]["made"] = {"title": "Garden", "steps": [{"new": [], "chart": row, "say": "We build beds.", "happens": []}], "facts": [], "seconds": 0}
    studio._save(saved)
    assert studio.project(project)["versions"][0]["drawn"] == ["Garden beds", "Class duty"]

    studio.judge(project, "v1", False, ["Class duty", "not there"], ["nonsense"], "")
    assert studio.project(project)["versions"][0]["feedback"] == {"good": False, "wrong": ["Class duty"], "reasons": [], "text": ""} and studio.state()["learned"] == {"liked": 0, "wrong": 1}
    studio.add_version(project, "retry")
    again = finish(studio, project)
    assert again["request"] == "The same without the wrong picture" and again["board"]["steps"][0]["chart"]["with"]["draws"] == ["seedling", "-"]

    studio.judge(project, "v1", None, [], [], "")
    assert studio.project(project)["versions"][0]["feedback"] is None and studio.state()["learned"]["wrong"] == 0
    studio.set_defaults({"learn": False})
    studio.judge(project, "v1", False, ["Class duty"], [], "")
    assert studio.state()["learned"]["wrong"] == 0 and studio._crew().learned is None
    with pytest.raises(UserError, match="no video"):
        studio.judge(project, "v9", True, [], [], "")
