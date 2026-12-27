"""What a new user gets: a folder from GitHub, a file to double-click, and nothing else to install."""

import hashlib
import importlib.util
import json
import re
from pathlib import Path

import pytest
from generator import models
from generator import studio as studio_module
from generator.studio import Studio, UserError

ROOT = Path(__file__).resolve().parents[2]
LOCK = json.loads((ROOT / "engine/engine.lock.json").read_text("utf-8"))
START, FIRST = (ROOT / "Manim-Claw.cmd").read_text("utf-8"), (ROOT / "tools/first-start.cmd").read_text("utf-8")


def _setup():
    spec = importlib.util.spec_from_file_location("setup_engine", ROOT / "tools/setup_engine.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_start_file_gets_the_pinned_python():
    """The command file cannot read JSON, so it has its own copy of the address and the checksum."""
    python = LOCK["components"]["python"]
    assert python["url"].replace("%", "%%") in FIRST and python["sha256"] in FIRST
    assert START.count(f"ready-{LOCK['engine_pack']}") == 2
    assert set(re.findall(r"unpacked-(\d+)", FIRST)) == {python["version"].split("+")[1]}


def test_command_files_have_windows_line_endings_in_every_download():
    assert "*.cmd text eol=crlf" in (ROOT / ".gitattributes").read_text("utf-8")


def test_the_built_app_belongs_to_the_source():
    """If this fails: npm run build, in apps/desktop."""
    folder = ROOT / "apps/desktop"
    files = ["index.html", *(f"src/{name}" for name in sorted(f.name for f in (folder / "src").iterdir()))]  # sorted like in JavaScript
    text = "".join(f"{f}\n{(folder / f).read_bytes().decode('utf-8').replace(chr(13) + chr(10), chr(10))}\n" for f in files)
    assert (folder / "dist/built-from.txt").read_text("utf-8") == hashlib.sha256(text.encode()).hexdigest()


def test_microsoft_files_are_added_only_if_windows_has_none(tmp_path):
    windows, llama, python = (tmp_path / n for n in ("windows", "llama", "python"))
    (python / "Lib/site-packages/numpy.libs").mkdir(parents=True)
    windows.mkdir()
    llama.mkdir()
    for name in ("vcruntime140.dll", "vcruntime140_1.dll", "Lib/site-packages/numpy.libs/msvcp140-a4c2.dll"):
        (python / name).write_text(name)
    add = _setup().add_microsoft_files
    assert add(llama, python, windows) == ["msvcp140.dll", "vcruntime140.dll", "vcruntime140_1.dll"]
    assert "numpy" in (llama / "msvcp140.dll").read_text() and add(llama, python, windows) == []
    for name in ("msvcp140.dll", "vcruntime140.dll", "vcruntime140_1.dll"):
        (llama / name).unlink()
        (windows / name).write_text("newer")
    assert add(llama, python, windows) == []


def test_the_list_of_models_is_complete_and_the_main_one_comes_first():
    rows = models._read(models.REGISTRY)
    assert rows[0]["id"] == models.MAIN and models.role(rows[0]) == "main" and set(models.jobs(rows[0])) == set(models.JOBS)
    levels = [models.LEVELS.index(models.level(m)) for m in rows]
    assert levels == sorted(levels) and set(levels) == {0, 1, 2, 3}  # from small to large
    for m in rows:
        assert set(models.jobs(m)) <= set(models.JOBS) and ("check" not in models.jobs(m) or "eyes" in m), m["id"]  # who checks pictures needs eyes
        assert m["min_ram_gb"] * 2**30 > 1.25 * models.full_size(m) and m["summary"], m["id"]
    files = [f["file"] for m in rows for f in models._files(m)]
    assert len(files) == len(set(files))
    assert all(re.fullmatch(r"[0-9a-f]{64}", f["sha256"]) and re.fullmatch(r"[0-9a-f]{40}", m["revision"]) for m in rows for f in models._files(m))


@pytest.fixture
def studio(tmp_path, monkeypatch):
    monkeypatch.setattr(studio_module.files, "documents_folder", lambda: tmp_path / "Documents")
    there = set()
    monkeypatch.setattr(models, "is_installed", lambda m: m["id"] in there)
    monkeypatch.setattr(models, "download", lambda model_id, *_: there.add(model_id))
    made = Studio(tmp_path / "app")
    made.there = there
    return made


def _download(studio, model_id):
    studio.download_model(model_id)
    for _ in range(200):
        if studio._download is None and model_id in studio.there:
            studio_module.time.sleep(0.03)
            return studio.settings()
        studio_module.time.sleep(0.01)
    raise TimeoutError


def test_a_planner_alone_makes_no_videos(studio):
    settings = _download(studio, "qwen3.5-9b")
    assert settings["planner"] == "qwen3.5-9b" and settings["model"] == models.MAIN
    with pytest.raises(UserError, match="Download the AI first"):
        studio.create("Explain a circle")


def test_models_get_their_jobs_when_they_arrive(studio):
    settings = _download(studio, models.MAIN)
    assert (settings["model"], settings["planner"]) == (models.MAIN, "")
    settings = _download(studio, "qwen3.5-9b")  # larger, but it must not become the artist
    assert (settings["model"], settings["planner"]) == (models.MAIN, "qwen3.5-9b")
    studio.choose_planner("")
    assert studio.settings()["planner"] == ""
    studio.choose_model("qwen3.5-9b")
    assert (studio.settings()["model"], studio.settings()["planner"]) == (models.MAIN, "qwen3.5-9b")
    studio.there.discard("qwen3.5-9b")  # somebody deleted the file
    assert studio.settings()["planner"] == ""


def test_every_step_can_have_its_own_model(studio):
    studio.there |= {models.MAIN, "qwen3.5-9b", "januscoder-8b"}
    studio.choose_step("draw", "")
    assert set(studio.settings()["steps"].values()) == {""}
    for step, model in (("read", "qwen3.5-9b"), ("build", "qwen3.5-9b"), ("plan", "qwen3.5-9b"), ("draw", "januscoder-8b")):
        studio.choose_step(step, model)
    assert studio.settings()["steps"] == {"read": "qwen3.5-9b", "plan": "qwen3.5-9b", "build": "qwen3.5-9b", "check": "", "draw": "januscoder-8b"}
    crew = studio._crew()
    assert (crew.reader, crew.thinker, crew.builder, crew.helper, crew.writer) == ("qwen3.5-9b", "qwen3.5-9b", "qwen3.5-9b", models.MAIN, "januscoder-8b")
    for step, model in (("check", "qwen3.5-9b"), ("read", "januscoder-8b"), ("build", "gemma-4-12b"), ("sing", models.MAIN)):  # cannot do it, or is not here
        with pytest.raises(UserError):
            studio.choose_step(step, model)
    studio.there.discard("qwen3.5-9b")
    assert studio.settings()["steps"]["read"] == ""
    studio.choose_step("draw", "")
    assert studio.settings()["model"] == models.MAIN


def test_only_a_planner_can_plan(studio):
    studio.there |= {models.MAIN, "januscoder-8b"}
    for wrong in ("januscoder-8b", "qwen3.5-9b"):
        with pytest.raises(UserError):
            studio.choose_planner(wrong)
