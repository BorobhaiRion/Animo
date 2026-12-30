"""Projects, versions, the one job that runs at a time and the line behind it. No web or window code in here.

A project is an ordinary folder that the user chooses a place for:

    My project/
        project.json      requests, settings and history
        output/           every finished video
        pictures/         photos and pictures the user added
        versions/v1/      the scene code, so a video can be made again later, and a small still

The app only remembers where these folders are. It never deletes them.
"""

from __future__ import annotations

import base64
import contextlib
import http.client
import json
import re
import secrets
import shutil
import statistics
import struct
import threading
import time
import traceback
from dataclasses import asdict
from pathlib import Path

from clawkit_shapes import check_shape

from . import changes, data, director, files, free, lessons, listen, mechanism, models, modules, planner, reader, team, voice
from .llm import DATA, ROOT, RUNTIME, LocalModel
from .pipeline import add_voice, make_video, run_worker, write_plan
from .process import Cancel, Cancelled, Child
from .room import Room
from .subtitles import to_srt
from .texts import list_texts, replace_texts, with_finished_words

LENGTHS = (10, 20, 30, 60)
QUALITIES = ("480p", "720p", "1080p", "1440p", "4k")
MOST_PICTURES = 6
LOOK = {"ratio": "shape", "style": "style", "voice": "voice"}  # kind of version: what it changes. "look" can change all three
REDRAWN = ("words", "look", *LOOK)  # new versions that do not need the model
STYLES = ("night", "paper", "chalkboard", "blueprint", "cartoon")
TONES = ("learn", "fun")  # an explanation with names and exact words, or a funny cartoon that is just as true
DEFAULTS = {"tone": "learn", "whom": "", "theme": "dark", "shape": "16:9", "seconds": 20, "quality": "720p", "style": "night", "voice": "", "check_plan": False, "ask": True, "learn": True, "sounds": True, "speaks": "en", "mode": "thorough"}
MODES = ("free", "best", "thorough", "fast")  # the AI writes the scene itself, two plans of which the better one stays, one plan with every picture checked, or everything in one go


class UserError(ValueError):
    """A message that is shown to the user as it is."""


def _write(path: Path, data) -> None:
    """Replace a file in one step, so a crash cannot leave half a project."""
    draft = path.with_suffix(".new")
    draft.write_text(json.dumps(data, ensure_ascii=False, indent=1), "utf-8")
    for left in range(40, -1, -1):
        try:
            draft.replace(path)
            return
        except PermissionError:  # Windows refuses while somebody reads the file, such as the window, a virus scanner or a backup
            if not left:
                raise
            time.sleep(0.05)


class Studio:
    def __init__(self, home: Path | None = None):
        self.home = home or DATA / "app"
        self.home.mkdir(parents=True, exist_ok=True)
        self._settings_file = self.home / "settings.json"
        self._list_file = self.home / "projects.json"
        self._lessons = lessons.Lessons(self.home / "lessons.json")
        self._ear = listen.Ear()
        self._lock = threading.RLock()
        self._times: dict[str, list] = {}
        self._room = Room()
        self._job: dict | None = None
        self._waiting: list[tuple[str, str]] = []  # project and version, the next one first
        self._cancel: Cancel | None = None
        self._download: dict | None = None
        self._download_cancel: Cancel | None = None
        shutil.rmtree(self.home / "work", ignore_errors=True)  # left over from a crash
        self._mark_interrupted()

    # -- reading -----------------------------------------------------------------------

    def _saved_settings(self) -> dict:
        return json.loads(self._settings_file.read_text("utf-8")) if self._settings_file.exists() else {}

    def settings(self) -> dict:
        saved = self._saved_settings()
        rows = models.overview()
        planners = [r["id"] for r in rows if r["installed"] and "plan" in r["jobs"] and r["role"] != "main"]
        rows = [r for r in rows if r["role"] != "planner"]  # it only plans, so it can never make a video alone
        there = [r["id"] for r in rows if r["installed"]]
        if saved.get("model") not in there:  # never chosen, or removed since: take the largest one that is there
            saved["model"] = max((r for r in rows if r["installed"] and r["fits"]), key=lambda r: r["size"])["id"] if any(
                r["installed"] and r["fits"] for r in rows) else there[0] if there else models.MAIN
        saved["planner"] = saved["planner"] if saved.get("planner") in planners else ""
        can = {m["id"]: models.jobs(m) for m in models.all_models() if m["id"] in {*planners, *there}}
        chosen = {**saved.get("steps", {}), "plan": saved["planner"], "draw": saved["model"]}
        saved["steps"] = {job: chosen.get(job, "") if job in can.get(chosen.get(job, ""), ()) and chosen[job] != models.MAIN else "" for job in models.JOBS}  # "" is the main AI
        saved.setdefault("place", str(files.documents_folder() / "Manim-Claw"))
        saved["defaults"] = {**DEFAULTS, **saved.get("defaults", {})}
        return saved

    def set_defaults(self, changes: dict) -> None:
        """What new videos start with, and how the app looks."""
        wanted = {**self.settings()["defaults"], **{k: v for k, v in changes.items() if k in DEFAULTS}}
        wanted["shape"] = check_shape(str(wanted["shape"]))
        wanted |= {k: bool(wanted[k]) for k in ("check_plan", "ask", "learn", "sounds")}
        if wanted["speaks"] not in dict(listen.LANGUAGES) or wanted["mode"] not in MODES or wanted["seconds"] not in LENGTHS or wanted["quality"] not in QUALITIES or wanted["theme"] not in ("system", "light", "dark"):
            raise UserError("Choose one of the options in the list.")
        self._check_look(wanted["style"], wanted["voice"])
        with self._lock:
            _write(self._settings_file, {**self.settings(), "defaults": wanted})

    def state(self) -> dict:
        with self._lock:
            job = {**self._job, "elapsed": round(time.time() - self._job["started"])} if self._job else None
            projects = self._list()
            return {"settings": self.settings(), "models": models.overview(), "job": job, "usual": self._usual(self._job["mode"] if self._job else None),
                    "team": {"helper": team.HELPER, "ready": self._has_helper()},
                    "waiting": [project for project, _ in self._waiting],
                    "download": dict(self._download) if self._download else None, "projects": projects,
                    "learned": self._lessons.count(), "voice": voice.overview(), "listen": listen.overview()}

    def _known(self) -> dict[str, str]:
        """Project id to folder."""
        return json.loads(self._list_file.read_text("utf-8")) if self._list_file.exists() else {}

    def _list(self) -> list[dict]:
        rows = []
        for project_id, folder in self._known().items():
            project = self._read(Path(folder))
            if project is None:  # moved, renamed or on a drive that is not connected
                rows.append({"id": project_id, "title": Path(folder).name, "changed": 0, "missing": True, "poster": None})
                continue
            poster = next((v["id"] for v in reversed(project["versions"]) if self._poster_of(Path(folder), v["id"]).exists()), None)
            rows.append({"id": project_id, "title": project["title"], "changed": project["changed"], "missing": False, "poster": poster})
            self._times[project_id] = [((v["model"], v.get("planner") or ""), v.get("mode", "fast"), v["took"]) for v in project["versions"]
                                       if v["status"] == "done" and v["kind"] in ("new", "retry")]
        return sorted(rows, key=lambda r: r["changed"], reverse=True)

    def _usual(self, mode: str | None) -> int | None:
        """How long this PC usually needs with the chosen model and way of working, from its own finished videos."""
        settings = self.settings()
        chosen = (settings["model"], "" if mode in ("fast", None) else settings["planner"])
        times = [took for rows in self._times.values() for model, way, took in rows if model == chosen and way == mode and took]
        return round(statistics.median(times)) if times else None

    @staticmethod
    def _read(folder: Path) -> dict | None:
        try:
            project = json.loads((folder / "project.json").read_text("utf-8"))
            return project if {"id", "title", "versions", "changed"} <= project.keys() else None
        except (OSError, ValueError, AttributeError):
            return None

    def project(self, project_id: str) -> dict:
        project, folder = self._load(project_id), self._path(project_id)
        for version in project["versions"]:
            version["texts"] = list_texts(self._words_of(version)) if version.get("code") else []
            version["poster"] = self._poster_of(folder, version["id"]).exists()
            version["drawn"] = lessons.pictures(version.get("made"))
            if version["video"] and not (folder / version["video"]).exists():
                version.update(video=None, message="This video was moved or deleted from the output folder.")
        return {**project, "folder": str(folder)}

    @staticmethod
    def _words_of(version: dict) -> str:
        """The scene with finished sentences. Older versions do not have them, so the code is used as it is."""
        return with_finished_words(version["code"], version.get("said") or [])

    def _path(self, project_id: str) -> Path:
        folder = self._known().get(project_id)
        if folder is None or not (Path(folder) / "project.json").exists():
            raise UserError("This project's folder can't be found. If you moved it, open Settings and choose the folder again under Open a project.")
        return Path(folder)

    def _load(self, project_id: str) -> dict:
        project = self._read(self._path(project_id))
        if project is None:
            raise UserError("This project's file is damaged. The videos are still in its output folder.")
        return project

    def _save(self, project: dict) -> None:
        project["changed"] = time.time()
        _write(self._path_of(project) / "project.json", project)

    def _path_of(self, project: dict) -> Path:
        return Path(self._known()[project["id"]])

    def _remember(self, project_id: str, folder: Path | None) -> None:
        with self._lock:
            known = self._known()
            if folder is None:
                known.pop(project_id, None)
                self._times.pop(project_id, None)
            else:
                known[project_id] = str(folder)
            _write(self._list_file, known)

    def _mark_interrupted(self) -> None:
        """After a crash or restart, unfinished versions must not look busy forever."""
        for folder in self._known().values():
            project = self._read(Path(folder))
            busy = [v for v in project["versions"] if v["status"] in ("working", "waiting")] if project else []
            for version in busy:
                version.update(status="stopped", message="The app was closed before this was finished.")
            if busy:
                _write(Path(folder) / "project.json", project)

    def video(self, project_id: str, version_id: str) -> Path:
        name = next((v["video"] for v in self._load(project_id)["versions"] if v["id"] == version_id), None)
        output = (self._path(project_id) / "output").resolve()
        path = (self._path(project_id) / name).resolve() if name else None
        if path is None or path.suffix != ".mp4" or output not in path.parents or not path.exists():
            raise UserError("This video was moved or deleted from the output folder.")
        return path

    @staticmethod
    def _poster_of(folder: Path, version_id: str) -> Path:
        return folder / "versions" / version_id / "poster.jpg"

    def poster(self, project_id: str, version_id: str) -> Path:
        path = self._poster_of(self._path(project_id), version_id)
        if not path.exists():
            raise UserError("There is no still of this video.")
        return path

    # -- folders -----------------------------------------------------------------------

    def choose_place(self) -> None:
        """Ask where new projects should be created."""
        now = Path(self.settings()["place"])
        chosen = files.ask_for_folder("Where should new projects be created?", now if now.exists() else now.parent)
        if chosen is not None:
            self.set_place(chosen)

    def set_place(self, folder: Path) -> None:
        if not files.can_write(folder):
            raise UserError("Windows doesn't allow saving in that folder. Choose another one, for example in Documents.")
        _write(self._settings_file, {**self.settings(), "place": str(folder)})

    def open_project(self, folder: Path | None = None) -> str | None:
        """Add an existing project folder to the list, for example after it was moved."""
        folder = folder or files.ask_for_folder("Choose a Manim-Claw project folder", Path(self.settings()["place"]))
        if folder is None:
            return None
        project = self._read(folder)
        if project is None:
            raise UserError("That folder isn't a Manim-Claw project. Choose the folder that contains project.json.")
        self._remember(project["id"], folder)
        return project["id"]

    def show_output(self, project_id: str) -> None:
        output = self._path(project_id) / "output"
        output.mkdir(exist_ok=True)
        files.show_folder(output)

    # -- models ------------------------------------------------------------------------

    def choose_model(self, model_id: str) -> None:
        model = models.find(model_id)
        if not models.is_installed(model):
            raise UserError("Download this model first.")
        if models.role(model) == "planner":
            self.choose_planner(model_id)
            return
        with self._lock:
            if self._job:
                raise UserError("Wait for the current video, or stop it, before changing the model.")
            _write(self._settings_file, {**self.settings(), "model": model_id})
            self._unload()

    def choose_planner(self, model_id: str) -> None:
        """The model that plans in Thorough. With "" the main AI does it. A video that is being made is not disturbed."""
        if model_id and ("plan" not in models.jobs(model := models.find(model_id)) or model_id == models.MAIN or not models.is_installed(model)):
            raise UserError("Download this model first.")
        with self._lock:
            _write(self._settings_file, {**self.settings(), "planner": model_id})

    def choose_step(self, job: str, model_id: str) -> None:
        """Which model does one step of the pipeline. "" is the main AI."""
        if job not in models.JOBS:
            raise UserError("Choose a step from the list.")
        if model_id and (job not in models.jobs(model := models.find(model_id)) or not models.is_installed(model)):
            raise UserError("Download this model first.")
        if job == "draw":
            self.choose_model(model_id or models.MAIN)
        elif job == "plan":
            self.choose_planner("" if model_id == models.MAIN else model_id)
        else:
            with self._lock:
                now = self.settings()
                _write(self._settings_file, {**now, "steps": {**now["steps"], job: model_id}})

    def download_model(self, model_id: str) -> None:
        def after() -> None:
            if model_id != models.MAIN:  # who downloads it wants to use it
                for job in models.jobs(models.find(model_id)):
                    with contextlib.suppress(UserError):  # a video is being made. It can be chosen later
                        self.choose_step(job, model_id)
            elif not models.is_installed(models.find(self.settings()["model"])):
                self.choose_model(model_id)

        size = models.full_size(models.find(model_id))
        self._fetch(model_id, size, lambda progress, cancel: models.download(model_id, progress, cancel), after)

    def download_voice(self) -> None:
        self._fetch("voice", voice.MANIFEST["size"], voice.download, lambda: None)

    def download_listen(self) -> None:
        self._fetch("listen", listen.MANIFEST["size"], listen.download, lambda: None)

    def begin_listening(self) -> None:
        if listen.is_installed():
            self._ear.begin()

    def listen(self, sent: str, more: bool = False) -> str:
        """The words of a recording. It is not kept. With ``more``, somebody is still speaking, so an empty answer is fine."""
        if not listen.is_installed():
            raise UserError("Download voice input first.")
        sound, language = base64.b64decode(sent), self.settings()["defaults"]["speaks"]
        try:
            words = self._ear.write(sound, language, more)
        except (models.ModelError, OSError, ValueError, http.client.HTTPException):
            if more:
                return ""
            traceback.print_exc()
            self._ear.close()
            try:  # once more in another way, before anybody has to repeat what they said
                words = listen.to_text(sound, language)
            except models.ModelError as problem:
                raise UserError(str(problem)) from None
        if not words and not more:
            raise UserError("I didn't hear anything. Check your microphone, and speak after the button has changed.")
        return words

    def _fetch(self, name: str, size: int, load, after) -> None:
        with self._lock:
            if self._download and not self._download["error"]:
                raise UserError("Something else is downloading. Wait for it or stop it first.")
            self._download = {"id": name, "done": 0, "size": size, "error": None}
            self._download_cancel = cancel = Cancel()

        def progress(done: int, _size: int) -> None:
            self._download["done"] = done

        def work() -> None:
            try:
                load(progress, cancel)
                self._download = None
                after()
            except Cancelled:
                self._download = None
            except models.ModelError as error:
                self._download["error"] = str(error)
            except Exception:  # noqa: BLE001
                traceback.print_exc()
                self._download["error"] = "The download failed. Try again. It will continue where it stopped."

        threading.Thread(target=work, daemon=True).start()

    def stop_download(self) -> None:
        if self._download_cancel:
            self._download_cancel.cancel()
        if self._download and self._download["error"]:
            self._download = None

    def _unload(self) -> None:
        self._room.empty()

    @staticmethod
    def _has_helper() -> bool:
        return models.is_installed(models.find(team.HELPER))

    def _crew(self, project: dict | None = None) -> team.Team:
        """Who does which step."""
        settings = self.settings()
        steps = settings["steps"]
        return team.Team(self._room, self.settings()["model"], steps["check"] or team.HELPER, on_load=self._loading, thinker=steps["plan"], reader=steps["read"], builder=steps["build"], whom=(project or {}).get("whom") or "", learned=self._lessons if settings["defaults"]["learn"] else None)

    def _ready_model(self) -> LocalModel:
        return self._room.enter(self.settings()["model"], on_load=self._loading)

    # -- making videos -----------------------------------------------------------------

    def create(self, prompt: str, shape: str = "16:9", seconds: int = 20, name: str = "",
               quality: str = "720p", pictures: list | None = None, style: str = "night", speaker: str = "",
               check_plan: bool = False, mode: str = "thorough", document: dict | None = None, tone: str = "learn", whom: str = "") -> str:
        prompt = " ".join(prompt.split())
        source, found = self._check_document(document) if document else (None, None)
        if found and len(prompt) < 4:
            prompt = data.ideas(found)[0]["text"]
        if len(prompt) < 4:
            raise UserError("Describe what the video should show.")
        if len(prompt) > 600:
            raise UserError("Keep the description under 600 characters. One idea per video works best.")
        self._need_model()
        checked = self._check_pictures(list(pictures or []), [])
        shape = check_shape(shape)
        if quality not in QUALITIES:
            raise UserError("Choose low, medium or high quality.")
        self._check_look(style, speaker)
        if mode not in MODES:
            raise UserError("Choose free, best of two, thorough or fast.")
        if tone not in TONES:
            raise UserError("Choose educational or fun.")
        if whom not in team.LEVELS:
            raise UserError("Choose who the video is for.")
        place = Path(self.settings()["place"])
        if not files.can_write(place):
            raise UserError("The project folder can't be used right now. Choose another folder and try again.")
        title = " ".join(name.split())[:60] or (found.title[:60].strip() if found else "") or (prompt if len(prompt) <= 60 else prompt[:57].rsplit(" ", 1)[0] + "…")
        project_id = secrets.token_hex(6)
        folder = files.free_path(place, files.safe_name(title))
        (folder / "output").mkdir(parents=True)
        self._remember(project_id, folder)
        project = {"id": project_id, "title": title, "prompt": prompt, "seconds": seconds if seconds in LENGTHS else 20, "quality": quality, "style": style, "voice": speaker, "mode": mode, "tone": tone, "whom": whom,
                   "created": time.time(), "pictures": self._save_pictures(folder, checked), "versions": []}
        if source:
            (folder / source["file"]).write_text(source.pop("text"), "utf-8")
            project["document"] = source
        self._start(project, {"kind": "new", "request": prompt, "shape": shape, "check_plan": bool(check_plan)})
        return project_id

    @staticmethod
    def _check_document(given: dict) -> tuple[dict, data.Document]:
        name, text = " ".join(str(given.get("name") or "Text").split())[:80], str(given.get("text") or "")
        if len(text) > data.MOST:
            raise UserError("This file is too long. Use one with up to about 100 pages, or copy the part you need.")
        found = data.read(text, name)
        if "\x00" in text or not data.ideas(found):
            raise UserError("There is too little to read in this file. It needs a few sentences or a table.")
        ending = next((e for e in (".md", ".csv", ".txt") if name.lower().endswith(e)), ".md")
        return {"name": name, "file": f"document{ending}", "text": text}, found

    def look_into(self, given: dict) -> dict:
        """What is in a file, and what a video about it could show. The AI is not needed for this. A PDF comes back as text."""
        if given.get("pdf"):
            given = {**given, "text": self._from_pdf(str(given["pdf"]))}
        source, found = self._check_document(given)
        return {"text": source["text"], "title": found.title, "words": found.words, "tables": [{"title": t.title, "rows": len(t.rows), "columns": len(t.headers), "figure": data.view(t).kind} for t in found.tables], "ideas": data.ideas(found)}

    def _from_pdf(self, sent: str) -> str:
        """Another process with little memory and time reads the file, so a broken one cannot stop the app."""
        folder = self.home / "work" / f"pdf-{secrets.token_hex(4)}"
        folder.mkdir(parents=True)
        try:
            (folder / "file.pdf").write_bytes(base64.b64decode(sent))
            with (folder / "log.txt").open("w") as log, Child([RUNTIME / "python/python.exe", "-I", "-X", "utf8", ROOT / "engine/generator/pdf.py", folder / "file.pdf", folder / "text.md"], log, cwd=folder, memory_gb=2, alone=True) as child:
                until = time.monotonic() + 60
                while (code := child.poll()) is None and time.monotonic() < until:
                    time.sleep(0.05)
            if code == 3:
                raise UserError("This PDF has a password. Save a copy without one, then add it again.")
            if code != 0 or not (folder / "text.md").exists():
                raise UserError("This PDF can't be read. Open it, copy the important part and paste it here.")
            text = (folder / "text.md").read_text("utf-8")
            if len(text.split()) < 15:
                raise UserError("There is no text in this PDF, only pictures, as in a scan. Type or paste the important part instead.")
            return text[:data.MOST]
        except ValueError as problem:
            raise problem if isinstance(problem, UserError) else UserError("This PDF is damaged.") from None
        finally:
            shutil.rmtree(folder, ignore_errors=True)

    def _document(self, project: dict) -> data.Document | None:
        if not (saved := project.get("document")):
            return None
        try:
            return data.read((self._path_of(project) / Path(saved["file"]).name).read_text("utf-8"), saved["name"])
        except (OSError, UnicodeDecodeError):
            raise UserError("The file of this project can't be read any more. Start a new video with it.") from None

    def _from_document(self, doc: data.Document, crew: team.Team, idea: str, version: dict, brief, given: dict) -> tuple[planner.Storyboard | None, bool]:
        """The plan for a file, and whether the program made all of it. Tables are never planned by the AI, because small models change numbers."""
        kind, table = data.choose(doc, idea)
        sample = " ".join(text for _, text in doc.sections) or " ".join(" ".join(r) for t in doc.tables for r in t.rows)
        if kind == "data":
            self._stage("Reading the numbers")
            board = data.story(table, idea, given["seconds"], data.is_english(sample))
        else:
            self._stage("Reading your file")
            wish = f"Explain the main idea of: {doc.title}" if doc.title and data._PLAIN_WISH.search(idea) else idea
            most = 3 if kind == "both" or given["seconds"] <= 10 else 5 if given["seconds"] <= 20 else 6
            points = planner.points(crew.director(planner.START), doc.title, wish, data.candidates(doc, idea), most, given["cancel"])
            text = (f"\nThe user gave a text. These are its most important points, in this order. Make one step for each, say only what they say, in simple words, and show each one with things "
                    "that everybody recognises:\n" + "\n".join(f"{i}. {p}" for i, p in enumerate(points, 1))) if len(points) > 1 else f"\nThe user gave this text. Say only what it says:\n{data.excerpt(doc, idea)}"
            board = mechanism.from_points(crew.planner(), doc.title, points, given["seed"], given["cancel"]) if len(points) > 1 else None
            board = board or crew.plan(wish, extra=text, points=points, brief=brief, on_step=self._stage, **given)
            if board and kind == "both":
                board = data.with_figure(board, table, idea, data.is_english(sample))
        if board and kind != "text" and not data.is_english(sample):
            self._stage("Writing the sentences")
            board = planner.in_language(crew.director(planner.START), board, sample, given["cancel"])
        return board, kind == "data"

    @staticmethod
    def _check_look(style: str, speaker: str) -> None:
        if style not in STYLES:
            raise UserError("Choose a style from the list.")
        try:
            voice.check(speaker)
        except ValueError as error:
            raise UserError(str(error)) from None
        if speaker and not voice.is_installed():
            raise UserError("Download the voice first.")

    def continue_plan(self, project_id: str, version_id: str, plan: list) -> None:
        """Make the video from a storyboard that the user has checked."""
        project = self._load(project_id)
        version = next((v for v in project["versions"] if v["id"] == version_id and v["status"] == "plan"), None)
        lines = [" ".join(str(line).split())[:160] for line in plan if str(line).strip()][:6]
        if version is None or not lines:
            raise UserError("Write at least one step for the storyboard.")
        self._need_model()
        project["versions"].remove(version)
        self._start(project, {**{k: version[k] for k in ("kind", "request", "shape", "base")}, "plan": lines, "checked": True, "board": version.get("board")}, number=version_id)

    def answer(self, project_id: str, version_id: str, answers: list) -> None:
        """Go on after the user has answered the questions about the idea. An empty answer lets the AI decide."""
        project = self._load(project_id)
        version = next((v for v in project["versions"] if v["id"] == version_id and v["status"] == "questions"), None)
        if version is None:
            raise UserError("These questions are answered already.")
        self._need_model()
        given = [{"question": q["question"], "answer": text} for q, a in zip(version["questions"], answers) if (text := " ".join(str(a).split())[:300])]
        project["versions"].remove(version)
        project["answers"] = given  # they also count for later versions
        self._start(project, {**{k: version[k] for k in ("kind", "request", "shape", "base")}, "check_plan": version.get("check_plan", False), "answers": given, "asked": True,
                              "brief": None if given else version["brief"]}, number=version_id)

    def add_version(self, project_id: str, kind: str, base: str | None = None, **options) -> None:
        project = self._load(project_id)
        source = next((v for v in project["versions"] if v["id"] == base), None) or next(
            (v for v in reversed(project["versions"]) if v.get("code")), None)
        shape = source["shape"] if source else project["versions"][-1]["shape"]
        version = {"kind": kind, "shape": shape, "base": source["id"] if source else None}
        if source and kind in ("change", *REDRAWN):
            version |= {k: source[k] for k in ("style", "voice", "tone") if k in source}
        if kind == "retry":
            version["request"] = "Make a different version"
            seen = next((v for v in reversed(project["versions"]) if v.get("video")), {})
            if (opinion := seen.get("feedback")) and not opinion["good"]:
                version |= {"request": "Make a better version", "opinion": opinion}
                if opinion["wrong"] and not opinion["reasons"] and not opinion["text"] and seen.get("made"):  # only pictures were wrong, so everything else stays
                    pairs = (lessons.lesson(project["prompt"], seen["made"], False, opinion["wrong"]) or {}).get("wrong", [])
                    version |= {"request": f"The same without the wrong picture{'s' if len(opinion['wrong']) > 1 else ''}", "mode": "thorough",
                                "board": asdict(lessons.without(planner.Storyboard(**seen["made"]), pairs)[0])}
            if "board" not in version and (checked := next((v for v in reversed(project["versions"]) if v.get("checked")), None)):
                version |= {"plan": checked["plan"], "checked": True, "board": checked.get("board")}  # keep the storyboard the user has corrected
        elif source is None:
            raise UserError("There is no finished video to change yet.")
        elif kind == "change":
            text = " ".join(str(options.get("text", "")).split())
            if len(text) < 3:
                raise UserError("Describe what to change.")
            version["request"] = text[:400]
        elif kind == "look" or kind in LOOK:
            wanted = {k: str(options[k]) for k in (LOOK.values() if kind == "look" else [LOOK[kind]]) if options.get(k) is not None}
            if not wanted:
                raise UserError("Nothing was changed.")
            if "shape" in wanted:
                wanted["shape"] = check_shape(wanted["shape"])
            version |= {"code": source["code"], "said": source.get("said"), **wanted, "request": self._describe_look(wanted)}
        elif kind == "words":
            changes = {int(k): str(v)[:300] for k, v in dict(options.get("changes", {})).items() if str(v).strip()}
            words = self._words_of(source)
            if not changes or max(changes) >= len(list_texts(words)):
                raise UserError("Nothing was changed.")
            version["request"] = "Change the words"
            version["code"] = replace_texts(words, changes)
            if source.get("made"):
                version["made"] = director.reworded(source["made"], {t["text"]: changes[t["id"]] for t in list_texts(words) if t["id"] in changes})
        else:
            raise UserError("Unknown action.")
        if kind in ("retry", "change"):
            self._need_model()
        self._check_look(version.get("style") or project.get("style") or "night", version.get("voice") or "")
        if kind in REDRAWN:
            version["plan"] = source["plan"]
            version.setdefault("made", source.get("made"))
        self._start(project, version)

    @staticmethod
    def _describe_look(wanted: dict) -> str:
        """The request in the user's words, such as "Change the ratio to 9:16 and read it aloud with Emma"."""
        name = next((v[1].split(",")[0] for v in voice.VOICES if v[0] == wanted.get("voice")), None)
        words = {"shape": f"change the ratio to {wanted.get('shape')}", "style": f"change the style to {wanted.get('style')}",
                 "voice": f"read it aloud with {name}" if name else "take the voice out"}
        parts = [words[k] for k in words if k in wanted]
        text = " and ".join([", ".join(parts[:-1]), parts[-1]] if len(parts) > 1 else parts)
        return text[0].upper() + text[1:]

    def judge(self, project_id: str, version_id: str, good: bool | None, wrong: list, reasons: list, text: str) -> None:
        """What the user thinks of a video. None takes it back."""
        with self._lock:
            if self._job and self._job["project"] == project_id:
                raise UserError("Wait until this video is finished, then say what you think.")
            project = self._load(project_id)
            version = next((v for v in project["versions"] if v["id"] == version_id and v.get("video")), None)
            if version is None:
                raise UserError("There is no video to judge here.")
            made = version.get("made")
            named = [w for w in lessons.pictures(made) if w in {str(x) for x in wrong}]
            version["feedback"] = None if good is None else {"good": good, "wrong": [] if good else named, "reasons": [] if good else [r for r in lessons.REASONS if r in reasons], "text": "" if good else " ".join(text.split())[:200]}
            self._save(project)
            if self.settings()["defaults"]["learn"] or good is None:
                self._lessons.put(f"{project_id}-{version_id}", None if good is None or good and project.get("document") else lessons.lesson(project["prompt"], made, good, named))  # texts all have the same request

    def forget_lessons(self) -> None:
        self._lessons.forget()

    def rename(self, project_id: str, title: str) -> None:
        """Only the title changes. The folder and finished videos keep their names, so nothing gets lost."""
        title = " ".join(title.split())[:60]
        if not title:
            raise UserError("Write a name for the project.")
        with self._lock:
            if self._job and self._job["project"] == project_id:
                raise UserError("Wait until this video is finished, then rename the project.")
            self._save({**self._load(project_id), "title": title})

    # -- pictures ----------------------------------------------------------------------

    def _check_pictures(self, given: list, taken: list[dict]) -> list[tuple[dict, bytes]]:
        """Names, sizes and format of new pictures. Nothing is saved before all of them are fine."""
        checked, names = [], {p["name"].lower() for p in taken}
        if len(given) + len(taken) > MOST_PICTURES:
            raise UserError(f"A project can have up to {MOST_PICTURES} pictures.")
        for row in given:
            name = " ".join(re.sub(r"[^\w \-]", " ", str(row.get("name", ""))).split())[:24]
            if not name:
                raise UserError("Give the picture a short name, such as me.")
            if name.lower() in names:
                raise UserError(f"There is already a picture called {name}. Choose another name.")
            names.add(name.lower())
            try:
                data = base64.b64decode(str(row.get("data", "")).removeprefix("data:image/png;base64,"), validate=True)
            except ValueError:
                data = b""
            # The window always sends PNG. The first bytes hold the format and the size.
            if data[:8] != b"\x89PNG\r\n\x1a\n" or len(data) < 57 or not all(0 < n <= 4096 for n in struct.unpack(">II", data[16:24])):
                raise UserError("This picture can't be used. Try a JPG or PNG file.")
            use = "head" if row.get("use") == "head" else "picture"
            checked.append(({"name": name, "use": use, "file": f"pictures/{files.safe_name(name)}.png"}, data))
        return checked

    @staticmethod
    def _save_pictures(folder: Path, checked: list[tuple[dict, bytes]]) -> list[dict]:
        for info, data in checked:
            (folder / "pictures").mkdir(exist_ok=True)
            (folder / info["file"]).write_bytes(data)
        return [info for info, _ in checked]

    def add_picture(self, project_id: str, picture: dict) -> None:
        project = self._load(project_id)
        checked = self._check_pictures([picture], project.get("pictures", []))
        with self._lock:
            if self._job and self._job["project"] == project_id:
                raise UserError("Wait until this video is finished, then add the picture.")
            project["pictures"] = [*project.get("pictures", []), *self._save_pictures(self._path(project_id), checked)]
            self._save(project)

    def _pictures(self, project: dict) -> list[dict]:
        folder = self._path_of(project).resolve()
        found = []
        for p in project.get("pictures", []):
            path = (folder / p["file"]).resolve()
            if folder not in path.parents or not path.is_file():
                raise UserError(f"The picture {p['name']} is missing from this project's pictures folder.")
            found.append({"name": p["name"], "use": p["use"], "path": path})
        return found

    def picture(self, project_id: str, number: int) -> Path:
        found = self._pictures(self._load(project_id))
        if number >= len(found):
            raise UserError("This picture is gone.")
        return found[number]["path"]

    def _need_model(self) -> None:
        if not models.is_installed(models.find(self.settings()["model"])):
            raise UserError("Download the AI first. You find it in Settings, under AI.")

    def _start(self, project: dict, version: dict, number: str | None = None) -> None:
        """Put a version in the line. It starts at once if nothing else is being made."""
        with self._lock:
            if self._is_busy(project["id"]):
                raise UserError("This project is already making a video. Wait for it or stop it first.")
            version = {"id": number or f"v{len(project['versions']) + 1}", "status": "waiting", "plan": [], "code": None, "video": None,
                       "message": None, "details": None, "took": None, "model": None,
                       "quality": project["quality"], "style": project.get("style") or "night", "voice": project.get("voice") or "",
                       "mode": project.get("mode") or "fast", "tone": project.get("tone") or "learn", "said": [], "base": None, "created": time.time(), **version}
            project["versions"].append(version)
            self._save(project)
            self._waiting.append((project["id"], version["id"]))
            self._next()

    def _is_busy(self, project_id: str) -> bool:
        return bool(self._job and self._job["project"] == project_id) or any(p == project_id for p, _ in self._waiting)

    def _next(self) -> None:
        """Start the next video in the line. The project is read again, because it may have changed while it waited."""
        with self._lock:
            while self._waiting and not self._job:
                project_id, version_id = self._waiting.pop(0)
                try:
                    project = self._load(project_id)
                    version = next(v for v in project["versions"] if v["id"] == version_id)
                    version["status"] = "working"
                    self._save(project)
                except (UserError, OSError, StopIteration):
                    continue  # the folder was moved or deleted while it waited
                self._cancel = Cancel()
                self._job = {"project": project_id, "version": version_id, "stage": "Getting ready", "plan": version["plan"], "started": time.time(),
                             "mode": version["mode"] if version["kind"] in ("new", "retry") else None}
                threading.Thread(target=self._work, args=(project, version, self._cancel), daemon=True).start()

    def _stage(self, text: str) -> None:
        if self._job:
            self._job["stage"] = text

    def _loading(self, begins: bool) -> None:
        """Loading a model comes in between, so the step before is shown again when it is ready."""
        if self._job and begins:
            self._job["after"] = self._job["stage"]
            self._stage("Getting the AI ready")
        elif self._job:
            self._stage(self._job.pop("after", "Planning the video"))

    def _whole_plan(self, lines: list[str]) -> None:
        """A new or corrected storyboard takes the place of the one before."""
        if self._job:
            self._job["plan"] = lines

    def _plan(self, lines: list[str]) -> None:
        """The storyboard while it is being written."""
        if self._job and len(lines) > len(self._job["plan"]):
            self._job["plan"] = lines

    def _work(self, project: dict, version: dict, cancel: Cancel) -> None:
        started = time.time()
        version["sounds"] = self.settings()["defaults"]["sounds"]
        # Manim creates many small files with long names, so the work happens in the app's own folder.
        out = self.home / "work" / project["id"]
        try:
            if version["kind"] in REDRAWN:
                self._redraw(project, version, out, cancel)
            else:
                self._write_with_model(project, version, out, cancel)
        except Cancelled:
            version.update(status="stopped", message="You stopped this one.")
        except models.ModelError as error:
            version.update(status="failed", message=str(error))
        except Exception as error:  # noqa: BLE001 - every failure must reach the user as a message
            version.update(status="failed", message="Something went wrong while making this video.", details=f"{type(error).__name__}: {error}")
            traceback.print_exc()
        version["took"] = round(time.time() - started)
        shutil.rmtree(out, ignore_errors=True)
        with self._lock:
            try:
                if version["code"]:
                    code = self._path_of(project) / "versions" / version["id"] / "scene.py"
                    code.parent.mkdir(parents=True, exist_ok=True)
                    code.write_text(version["code"], "utf-8")
                self._save(project)
            except (OSError, KeyError):
                traceback.print_exc()  # the folder disappeared or was removed from the list while this ran
            self._job = self._cancel = None
            self._next()

    def _write_with_model(self, project: dict, version: dict, out: Path, cancel: Cancel) -> None:
        if version["kind"] == "change" and self._change(project, version, out, cancel):
            return
        if version["mode"] == "free" and version["kind"] in ("new", "retry"):
            try:
                if self._has_helper() and self._write_freely(project, version, out, cancel):
                    return
            except Cancelled:
                raise
            except Exception:  # noqa: BLE001 - the other ways nearly always lead to a video
                traceback.print_exc()
            version["mode"] = "thorough"
            version["fell_back"] = True
        if version["tone"] == "fun" and version["kind"] in ("new", "retry") and self._has_helper():
            try:
                if self._write_cartoon(project, version, out, cancel):
                    return
            except Cancelled:
                raise
            except Exception:  # noqa: BLE001 - an explanation is better than nothing
                traceback.print_exc()
        if version["mode"] != "fast" and version["kind"] in ("new", "retry"):
            try:
                if self._has_helper() and self._write_with_team(project, version, out, cancel):
                    return
            except Cancelled:
                raise
            except Exception:  # noqa: BLE001 - whatever went wrong in the team, there is still the other way
                traceback.print_exc()
            version["mode"] = "fast"  # a simple way that works is better than none
        base = next((v for v in project["versions"] if v["id"] == version["base"]), None) if version["kind"] == "change" else None
        model = self._ready_model()
        cancel.check()
        if version.pop("check_plan", False):
            self._stage("Planning the video")
            lines = write_plan(model, team.with_answers(project["prompt"], project.get("answers")), version["shape"], project["seconds"], pictures=self._pictures(project), cancel=cancel, on_plan=self._plan)
            version.update(status="plan" if lines else "failed", plan=lines, model=model.id,
                           message=None if lines else "The storyboard didn't work this time. Try again.")
            return
        result = make_video(
            model, lessons.told(team.with_answers(project["prompt"], project.get("answers")), version.get("opinion")), out, "free" if base and "FreeScene" in (base["code"] or "") else "kit", shape=version["shape"], seconds=project["seconds"], seed=len(project["versions"]) * 100,
            quality=version["quality"], previous=base["code"] if base else None, change=version["request"] if base else None,
            pictures=self._pictures(project), style=version["style"], voice=version["voice"], sounds=version["sounds"], plan=version["plan"] if version.get("checked") else None,
            cancel=cancel, on_step=self._stage, on_plan=self._plan,
        )
        self._finish(project, version, result)

    def _write_freely(self, project: dict, version: dict, out: Path, cancel: Cancel) -> bool:
        """The AI writes the scene itself. False if there is a file, whose numbers a program has to copy, or if nothing came out of it."""
        if self._document(project):
            return False
        crew = self._crew(project)
        brief = self._read_idea(project, version, crew, cancel)
        if version["status"] == "questions":
            return True
        idea = lessons.told(team.with_answers(project["prompt"], project.get("answers")), version.get("opinion"))
        given = {"shape": version["shape"], "seconds": project["seconds"], "seed": len(project["versions"]) * 100, "cancel": cancel}
        extra = team.LEVELS.get(crew.whom, "") + (free.FUN if version["tone"] == "fun" else "")
        scene, told = None, project.get("story")
        if version.get("checked"):  # the user has read the sentences, and may have changed them
            shows = [m["shows"] for m in told["modules"]] if told and len(told["modules"]) == len(version["plan"]) else [""] * len(version["plan"])
            scene = modules.Scene((told or {}).get("title", project["title"]), (told or {}).get("picture", ""), [{"shows": a, "say": b} for a, b in zip(shows, version["plan"])])
        elif version.pop("check_plan", False):
            self._stage("Thinking of a story")
            scene = free.story(crew, idea, brief, extra=extra, **given)
            if scene is None:
                return False
            project["story"] = {"title": scene.title, "picture": scene.picture, "modules": scene.modules}
            version.update(status="plan", plan=scene.lines(), model=self.settings()["model"], message=None)
            return True
        try:
            result = free.make_video(crew, idea, out, quality=version["quality"], style=version["style"], voice=version["voice"], sounds=version["sounds"], pictures=self._pictures(project), brief=brief, scene=scene, extra=extra,
                                     on_step=self._stage, on_plan=self._whole_plan, **given)
        except ValueError:  # no version of the code works
            return False
        if not result.video:
            return False
        version["planner"] = crew.thinker
        self._finish(project, version, result)
        return True

    def _write_with_team(self, project: dict, version: dict, out: Path, cancel: Cancel) -> bool:
        """One model plans, one builds step by step, one looks. False if this did not lead to a video."""
        chosen, crew = self.settings(), self._crew(project)
        brief = self._read_idea(project, version, crew, cancel)
        if version["status"] == "questions":
            return True
        idea = lessons.told(team.with_answers(project["prompt"], project.get("answers")), version.get("opinion"))
        given = {"pictures": self._pictures(project), "seconds": project["seconds"], "shape": version["shape"], "seed": len(project["versions"]) * 100, "cancel": cancel}
        board = planner.Storyboard(**version["board"]) if version.get("board") else None
        doc, sure = self._document(project), False
        if doc and board and version.get("checked") and len(board.steps) == len(version["plan"]):  # the user changed sentences, and the numbers stay
            board = planner.Storyboard(board.title, [{**s, "say": say} for s, say in zip(board.steps, version["plan"])], board.facts)
        elif doc and board is None:
            board, sure = self._from_document(doc, crew, idea, version, brief, given)
            if board is None:
                return False
            if version.pop("check_plan", False):
                version.update(board=asdict(board), status="plan", plan=board.lines(), model=self.settings()["model"], message=None)
                return True
        elif board and board.form and version.get("checked") and len(board.steps) == len(version["plan"]):  # other words in the same picture
            board = changes.with_words(board, version["plan"])
        if version.pop("check_plan", False) or (version.get("checked") and (board is None or board.lines() != version["plan"])):
            wish = ("\nUse exactly these steps, in this order:\n" + "\n".join(f"{i}. {line}" for i, line in enumerate(version["plan"], 1))) if version.get("checked") else ""
            self._stage("Planning the video")
            board = crew.plan(idea, extra=wish, brief=brief, on_step=self._stage, **given)
            if board is None:
                return False
            version["board"] = asdict(board)
            if not version.get("checked"):
                version.update(status="plan", plan=board.lines(), model=self.settings()["model"], message=None)
                return True
        try:
            result = team.make_video(crew, idea, out, quality=version["quality"], style=version["style"], voice=version["voice"], sounds=version["sounds"], board=board, review=not sure, brief=brief, two=version["mode"] == "best",
                                     on_step=self._stage, on_plan=self._whole_plan, **given)
        except ValueError:  # no plan, or no scene that works
            return False
        if not result.video:
            return False
        version["planner"] = crew.thinker
        self._finish(project, version, result)
        if chosen["planner"] and not crew.thinker and not version["message"]:
            version["message"] = "The larger planner needs more free memory, so the main AI planned this video. Close other programs if you want to use it."
        return True

    def _read_idea(self, project: dict, version: dict, crew: team.Team, cancel: Cancel) -> reader.Brief | None:
        """The idea as a strict brief. If something is unclear, the version stops here with questions for the user."""
        saved = version.get("brief") or project.get("brief")
        if saved:
            return reader.Brief(**{**saved, "questions": []})
        asks = not version.get("asked") and not project.get("document") and project.get("answers") is None and self.settings()["defaults"]["ask"]
        if not asks and not crew.thinker and not crew.builder:  # one model alone plans from the user's own words
            return None
        self._stage("Reading your idea")
        try:
            brief = crew.read(project["prompt"], project.get("answers"), self._pictures(project), cancel)
        except Cancelled:
            raise
        except Exception:  # noqa: BLE001 - the video can also be planned from the idea itself
            traceback.print_exc()
            brief = None
        if brief is None:
            return None
        if brief.questions and asks:
            version.update(status="questions", questions=brief.questions, brief=brief.to_json(), model=self.settings()["model"], message=None)
            return brief
        brief.questions = []
        project["brief"] = brief.to_json()
        return brief

    def _write_cartoon(self, project: dict, version: dict, out: Path, cancel: Cancel, extra: str = "") -> bool:
        """The fun way. False if no script came out of it, or if it is about a table, which needs its numbers and no jokes."""
        crew = self._crew(project)
        board = planner.Storyboard(**version["board"]) if version.get("board") else None
        if board and (board.form or {}).get("part") != "story":
            return False
        if board is None and self._read_idea(project, version, crew, cancel) and version["status"] == "questions":
            return True
        given = {"pictures": self._pictures(project), "seconds": project["seconds"], "seed": len(project["versions"]) * 100, "cancel": cancel}
        idea = lessons.told(team.with_answers(project["prompt"], project.get("answers")), version.get("opinion"))
        if board is None and (doc := self._document(project)):
            kind, _ = data.choose(doc, idea)
            if kind == "data":
                return False
            self._stage("Reading your file")
            points = planner.points(crew.director(planner.START), doc.title, idea, data.candidates(doc, idea), 5, cancel)
            idea = f"Explain the main idea of: {doc.title}" if doc.title and data._PLAIN_WISH.search(idea) else idea
            extra += "\nThe facts come from this text. Say only what it says:\n" + ("\n".join(f"- {p}" for p in points) or data.excerpt(doc, idea))
        if version.get("checked") and (board is None or len(board.steps) != len(version["plan"])):
            extra += "\nUse exactly these steps, in this order:\n" + "\n".join(f"{i}. {line}" for i, line in enumerate(version["plan"], 1))
            board = None
        if board is None:
            self._stage("Writing the script")
            board = crew.cartoon(idea, extra=extra, **given)
            if board is None:
                return False
        elif version.get("checked"):
            board = changes.with_words(board, version["plan"])
        if version.pop("check_plan", False) and not version.get("checked"):
            version.update(board=asdict(board), status="plan", plan=board.lines(), model=self.settings()["model"], message=None)
            return True
        return self._film(project, version, crew, board, out, cancel)

    def _film(self, project: dict, version: dict, crew: team.Team, board: planner.Storyboard, out: Path, cancel: Cancel, review: bool = False) -> bool:
        """A finished plan as a video."""
        result = team.make_video(crew, project["prompt"], out, quality=version["quality"], style=version["style"], voice=version["voice"], sounds=version["sounds"], board=board, review=review,
                                 pictures=self._pictures(project), seconds=project["seconds"], shape=version["shape"], cancel=cancel, on_step=self._stage, on_plan=self._whole_plan)
        if not result.video:
            return False
        self._finish(project, version, result)
        return True

    def _change(self, project: dict, version: dict, out: Path, cancel: Cancel) -> bool:
        """What the user wants to be different. The AI says what is meant, and the program changes exactly that. False if only the coding model can still try it."""
        base = next((v for v in project["versions"] if v["id"] == version["base"]), None)
        if base is None:
            return False
        text, crew = version["request"], self._crew(project)
        old = planner.Storyboard(**base["made"]) if base.get("made") else None
        wish = changes.clear(text)
        if wish is None and not self._has_helper():
            return False
        if wish is None:
            self._stage("Reading your wish")
            if old is None:  # made in one go, without a plan. If the idea was wrong, there is a new one, and otherwise the code is changed
                if not changes.is_unhappy(text):
                    return False
                wish = changes.Wish(again=True)
            else:
                wish = changes.understand(crew.director(planner.START), old, text, cancel)
        if {"fun": "funny", "learn": "serious"}[version["tone"]] in wish.settings:  # it is funny already, but not funny enough
            wish.again = True
        did, tone = self._set_up(version, wish.settings), version["tone"]
        if version["status"] == "failed":
            return True
        project["tone"] = version["tone"]
        if wish.again or tone != (base.get("tone") or "learn"):
            return self._plan_anew(project, version, crew, wish, did, out, cancel)
        if not wish.edits:  # the same scene, filmed in another way
            how = changes.set_up(old.how if old else changes.how_of(base["code"]), wish.settings)
            version.update(code=changes.with_how(base["code"], how), plan=base["plan"], made=asdict(changes.replace(old, how=how)) if old else None, did=did)
            self._redraw(project, version, out, cancel)
            return True
        self._stage("Making the change")
        changer = changes.Changer(changes.replace(old, how=changes.set_up(old.how, wish.settings)))
        changer.make(wish.edits)
        board = changer.board
        if board.form and board.form["part"] not in ("story", "way", "loop") and any(e["do"] in ("act", "add") for e in changer.left):  # its picture has no place for this, so the scene is built freely
            crew.free = True
            return self._plan_anew(project, version, crew, changes.Wish(again=True), did, out, cancel)
        if changer.left:
            before = director.cast(board).steps
            self._stage("Changing the plan")
            made = changes.rewrite(crew.director(planner.START), board, text, project["prompt"], version["shape"], len(project["versions"]) * 100, cancel)
            if made is None or director.cast(made).steps == before and not changer.did:
                return self._plan_anew(project, version, crew, wish, did, out, cancel)
            if director.cast(made).steps != before:
                board, changer.did = made, [*changer.did, *changes.told(changer.left)]
        if not changer.did and not did:
            return self._plan_anew(project, version, crew, wish, did, out, cancel)
        version["did"] = [*changer.did, *did]
        try:
            if self._film(project, version, crew, board, out, cancel):
                return True
        except ValueError:  # the changed scene does not work
            traceback.print_exc()
        return self._plan_anew(project, version, crew, wish, did, out, cancel)

    def _set_up(self, version: dict, settings: list[str]) -> list[str]:
        """Wishes about the whole video. Returns what was done, in words."""
        for s in settings:
            if s in ("tall", "wide", "square"):
                version["shape"] = {"tall": "9:16", "wide": "16:9", "square": "1:1"}[s]
            elif s.startswith("style "):
                version["style"] = s.split()[1]
            elif s in ("sounds", "no sounds"):
                version["sounds"] = s == "sounds"
            elif s == "no voice":
                version["voice"] = ""
            elif s == "with voice":
                if not voice.is_installed():
                    version.update(status="failed", message="For this, the app needs its voice first. You find it under Voice in the box for a new video. It is one download.")
                    return []
                version["voice"] = version["voice"] or self.settings()["defaults"]["voice"] or voice.VOICES[0][0]
            elif s in ("funny", "serious"):
                version["tone"] = "fun" if s == "funny" else "learn"
                if version["tone"] == "fun" and version["style"] == "night" or version["tone"] == "learn" and version["style"] == "cartoon":
                    version["style"] = "cartoon" if version["tone"] == "fun" else "night"
        return [changes.SETTINGS[s] for s in settings]

    def _plan_anew(self, project: dict, version: dict, crew: team.Team, wish: changes.Wish, did: list[str], out: Path, cancel: Cancel) -> bool:
        """The idea itself was not what the user wanted, so there is a new plan, and the AI knows what was wrong."""
        text = version["request"]
        why = changes.for_a_new_plan(text) if wish.again else ""  # only told in another way, so nothing was wrong
        about = project["prompt"] + why
        crew.must = changes.asked_for(text) if wish.again else ()
        version["did"] = ["a completely new plan", *did] if wish.again else did
        base = next((v for v in project["versions"] if v["id"] == version["base"]), None)
        told = [] if wish.again or not base or not base.get("made") else planner.Storyboard(**base["made"]).lines()  # the same story in the same order, only told in another way
        doc = self._document(project)
        try:
            if version["tone"] == "fun":
                version["board"] = None
                return self._write_cartoon(project, version, out, cancel, extra=why + ("\nThis is what happens, in the right order. Keep to it:\n" + "\n".join(f"- {t}" for t in told) if told else ""))
            board = None
            if len(told) > 2 and len(told) < 7:
                self._stage("Planning the video")
                board = mechanism.from_points(crew.planner(), base["made"]["title"], told, len(project["versions"]) * 100, cancel, causes=True, seen=changes.things(planner.Storyboard(**base["made"])))
            elif doc:
                board, _ = self._from_document(doc, crew, about, version, None, {"pictures": self._pictures(project), "seconds": project["seconds"], "shape": version["shape"], "seed": len(project["versions"]) * 100, "cancel": cancel})
            result = team.make_video(crew, team.with_answers(about, project.get("answers")), out, quality=version["quality"], style=version["style"], voice=version["voice"], sounds=version["sounds"], board=board, review=board is None,
                                     pictures=self._pictures(project), seconds=project["seconds"], shape=version["shape"], seed=len(project["versions"]) * 100, cancel=cancel, on_step=self._stage, on_plan=self._whole_plan)
        except ValueError:
            version.update(status="failed", message="I didn't find a good plan for this. Say in one sentence what the video should show.")
            return True
        if not result.video:
            return False
        self._finish(project, version, result)
        return True

    def _finish(self, project: dict, version: dict, result) -> None:
        best = result.attempts[result.best]
        base = next((v for v in project["versions"] if v["id"] == version["base"]), None) if version["kind"] == "change" else None
        if base and best.code == base.get("code"):  # the same video again would only confuse
            version.update(status="failed", message="I didn't manage this change. Try to say it in other words, and name the thing you mean, such as \"make the bank blue\".")
            return
        version.update(model=result.model, code=best.code if best.ok else None, said=best.said, plan=self._job["plan"], made=result.board)
        if result.video:
            version.update(status="done", video=self._keep(result.video, project, version), duration=result.duration or best.duration,
                           said=result.said or best.said, message=result.note)
            if version.pop("fell_back", False):
                version["message"] = "The AI's own code didn't work this time, so this video was made the Thorough way. Try again for a free one."
            elif best.simple:
                version["message"] = "The first ideas didn't work, so this is a simpler version. Try again for a different one."
            elif best.cost:
                version["message"] = "Something may look a little off in this one. Try again for a different version."
                version["details"] = "\n".join(i["message"] for i in best.issues)
        else:
            version.update(status="failed", details=best.error, message=(
                "This idea didn't work as a video. Try again, or describe one thing to show, such as a graph, a shape or a few steps."))

    def _redraw(self, project: dict, version: dict, out: Path, cancel: Cancel) -> None:
        self._stage("Checking the layout")
        job = {"code": version["code"], "shape": version["shape"], "seed": 0,
               "pictures": {p["name"]: str(p["path"]) for p in self._pictures(project)}, "style": version["style"]}
        checked = run_worker({**job, "action": "check"}, out / "try0", 60, cancel)
        speech, note = [], None
        if version["voice"] and checked["ok"]:
            self._stage("Speaking the text")
            speech, note = add_voice(checked.get("said", []), version["voice"], out / "speech", cancel)
        self._stage("Making the video")
        result = run_worker({**job, "action": "render", "quality": version["quality"], "fps": 30, "speech": speech, "sounds": version["sounds"]}, out / "render", 600, cancel) if checked["ok"] else checked
        if not result["ok"]:
            version.update(status="failed", message="This change broke the video. The earlier version is still there.", details=result["error"])
            return
        version.update(status="done", video=self._keep(result["video"], project, version), duration=result["duration"], message=note,
                       said=result.get("said", []))
        if checked.get("issues"):
            version.update(message="The text may not fit well here. Try shorter words or another ratio.",
                           details="\n".join(i["message"] for i in checked["issues"]))

    def _keep(self, video: str, project: dict, version: dict, note: str = "") -> str:
        """Move a finished video into the project's output folder under a readable name."""
        folder = self._path_of(project)
        (folder / "output").mkdir(exist_ok=True)
        name = f"{files.safe_name(project['title'])} - version {version['id'][1:]}{note}"
        target = files.free_path(folder / "output", name, ".mp4")
        shutil.move(video, target)
        still = Path(video).with_suffix(".jpg")
        if still.exists() and not note:
            poster = self._poster_of(folder, version["id"])
            poster.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(still, poster)
        return f"output/{target.name}"

    def save(self, project_id: str, version_id: str, quality: str, fps: int) -> dict:
        """Render a finished version in another quality, into the same output folder."""
        project = self._load(project_id)
        version = next((v for v in project["versions"] if v["id"] == version_id and v["status"] == "done"), None)
        if version is None or quality not in QUALITIES or fps not in (30, 60):
            raise UserError("That video can't be saved.")
        if (quality, fps) == (version["quality"], 30) and version["video"]:
            return {"name": Path(version["video"]).name}
        with self._lock:
            if self._job:
                raise UserError("A video is being made right now. Save this one when it is finished.")
            self._cancel = cancel = Cancel()
            self._job = {"project": project_id, "version": version_id, "stage": f"Saving in {quality}", "plan": [], "started": time.time(), "mode": None}
        work = self.home / "work" / f"{project_id}-save"
        try:
            pictures = {p["name"]: str(p["path"]) for p in self._pictures(project)}
            speech, _ = add_voice(version.get("said") or [], version.get("voice") or "", work / "speech", cancel)
            result = run_worker({"action": "render", "code": version["code"], "shape": version["shape"], "quality": quality,
                                 "fps": fps, "seed": 0, "pictures": pictures, "style": version.get("style") or "night", "speech": speech, "sounds": bool(version.get("sounds"))}, work, 3600, cancel)
            if not result["ok"]:
                raise UserError("Saving failed. Try a lower quality.")
            note = f" - {quality}" + (" 60 fps" if fps == 60 else "")
            return {"name": Path(self._keep(result["video"], project, version, note)).name}
        except Cancelled:
            raise UserError("Saving was stopped.") from None
        except OSError:
            raise UserError("The video could not be saved. Check that there is space on the drive.") from None
        finally:
            shutil.rmtree(work, ignore_errors=True)
            with self._lock:
                self._job = self._cancel = None
                self._next()

    def subtitles(self, project_id: str, version_id: str) -> dict:
        """Write a subtitle file next to the video, with the same name."""
        video = self.video(project_id, version_id)
        version = next(v for v in self._load(project_id)["versions"] if v["id"] == version_id)
        if not any(s.get("start") for s in version.get("said") or []):
            raise UserError("This older video has no subtitles. Make a new version to get them, for example with Change look.")
        target = video.with_suffix(".srt")
        target.write_text(to_srt(version["said"], version["duration"]), "utf-8")
        return {"name": target.name}

    def code(self, project_id: str, version_id: str) -> dict:
        """Write the source code next to the video. A file that somebody has changed is kept."""
        from render import with_header

        video, project = self.video(project_id, version_id), self._load(project_id)
        version = next(v for v in project["versions"] if v["id"] == version_id)
        if not version.get("code"):
            raise UserError("There is no code for this video.")
        used = [p["name"] for p in project.get("pictures") or [] if re.search(rf"""["']{re.escape(p["name"])}["']""", version["code"], re.I)]
        text = with_header(version["code"], project["title"], version["shape"], version.get("style") or "night", used)
        target, number = video.with_suffix(".py"), 2
        while target.exists() and target.read_text("utf-8", "replace") != text:
            target, number = video.with_name(f"{video.stem} ({number}).py"), number + 1
        target.write_text(text, "utf-8")
        return {"name": target.name}

    def stop(self, project_id: str | None = None) -> None:
        """Stop what is being made. With a project, only that one, and also if it is still waiting in the line."""
        with self._lock:
            if project_id and (waiting := next((w for w in self._waiting if w[0] == project_id), None)):
                self._waiting.remove(waiting)
                project = self._load(project_id)
                for version in project["versions"]:
                    if version["id"] == waiting[1]:
                        version.update(status="stopped", message="You stopped this one before it started.")
                self._save(project)
            elif self._cancel and self._job and project_id in (None, self._job["project"]):
                self._cancel.cancel()

    def forget(self, project_id: str) -> None:
        """Take a project off the list. Its folder and videos stay where they are."""
        if self._is_busy(project_id):
            raise UserError("Stop the video that is being made before removing this project.")
        self._remember(project_id, None)

    def close(self) -> None:
        self._waiting.clear()  # the next start marks them as stopped
        self.stop()
        self.stop_download()
        self._ear.close()
        self._unload()
