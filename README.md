# Manim-Claw

Type an idea, get a Manim animation. Everything runs on your own PC: no account, no cloud, no coding.

> **Status: early development.** The app works on Windows and opens in its own window. There is no installer yet.
> In our last test, 9 of 15 videos were good. Always check the facts before you share a video.
> See [docs/status.md](docs/status.md).
> Manim-Claw is an independent project. It is not made or endorsed by the Manim Community.

| Start with an idea | Get a video, then ask for changes |
|---|---|
| ![Start screen with a message box and three example videos](docs/images/start.jpg) | ![A video about vaccines after the request to make the virus red and bigger](docs/images/conversation.jpg) |

## How it works

1. **A planner thinks like a teacher.** A small AI model writes the facts first, then plans the video like a play on a
   stage: who comes on, where they stand, what happens, and one sentence for each step.
2. **A layout program sets the stage.** The planner only says "house, right of the bank". The program finds places
   where nothing overlaps and nothing leaves the screen, in wide, tall and square videos.
3. **Pictures come from a box of about 1,300 colour drawings**, and from charts, graphs and formulas. Calculations and
   sizes are worked out by the app itself. If no drawing fits, a second, optional model makes one.
4. **A checker looks at every picture** and compares it with its sentence. A step with a mistake is planned again.

Nothing is limited to ready-made scenes. How it is built: [docs/architecture.md](docs/architecture.md).

Videos can speak: choose one of 15 voices in 6 languages, and the captions are read aloud, offline. There are four
styles and subtitle files. If you like, you check the storyboard first.

You can add pictures too. Crop your head out of a photo, call it "me", and ask for "me waving and explaining
gravity". The model only learns the name. The photo stays in your project folder.

## Try the app

**Set it up once.** You need Windows, Python 3.11 or newer, Node.js 20 or newer, 8 GB of memory (16 GB is better) and
about 6 GB of disk space.

```powershell
python tools/setup_engine.py engine
cd apps/desktop; npm install; npm run build; cd ../..
```

**Then double-click `Manim-Claw.cmd`.** The app opens in its own window. Close the window to end it.

The app comes without its AI. On the first start it offers the download (3.4 GB). You can stop and continue it at any
time. An optional second model (5.0 GB) draws things that have no ready drawing. It needs 16 GB of memory.

The engine and models are stored in `.runtime/`. Delete that folder to remove them. Set `CLAW_DATA` to keep
models and settings in another folder.
Each project is a normal folder, by default in `Documents\Manim-Claw`, with finished videos in `output`.

To make one video without the app:

```powershell
python engine/make.py "Explain the Pythagorean theorem" --shape 16:9 --quality 720p
```

| Option | Choices |
|---|---|
| `--shape` | `16:9`, `9:16`, `1:1`, `4:5`, or any ratio such as `3:2` |
| `--quality` | `480p`, `720p`, `1080p`, `1440p`, `4k` |
| `--fps` | `30`, `60` |
| `--model` | `januscoder-8b`, or `qwen3.5-4b` for 8 GB PCs |

**Do not run code from people you don't trust with this version.** Code written by the AI is checked before
it runs, but the Windows sandbox that isolates it arrives in stage 2.

## Folders

| Folder | Contents |
|---|---|
| `engine/clawkit` | Scene kit: layout, charts, graphs, stick figures, drawings, styles, formulas without LaTeX |
| `engine/worker` | Code check, layout inspector, fact check, rendering |
| `engine/generator` | Local model, repair loop, projects, voice |
| `engine/voice` | Turns captions into speech |
| `apps/desktop` | The app window |
| `prompts` | Instructions, examples and 44 scene recipes for the model |
| `models/registry.json` | Supported models with checksums |
| `bench` | Test prompts, runner, blind scoring page |
| `docs` | Build plan, status and [licences of everything used](docs/third-party.md) |
| `docs/research` | Studies of tools, models and similar apps |

## Tests

```powershell
cd engine
..\.runtime\python\python.exe -m pytest
```

All tests take several minutes. To run a quarter of them in each of four terminals, first set `$env:CLAW_TEST_PART = "1/4"`, then `"2/4"` and so on.

## Licence

[GPL-3.0](LICENSE). The models have their own licences, listed in `models/registry.json`.
