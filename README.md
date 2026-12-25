# Manim-Claw

Type an idea, get a Manim animation. Everything runs on your own PC: no account, no cloud, no coding.

> **Status: early development.** The app works in a browser window on Windows. There is no installer yet.
> See [docs/status.md](docs/status.md).
> Manim-Claw is an independent project. It is not made or endorsed by the Manim Community.

| Start with an idea | Get a video, then ask for changes |
|---|---|
| ![Start screen with a message box and three example videos](docs/images/start.jpg) | ![A conversation with a finished video about a sunflower](docs/images/conversation.jpg) |

## How it works

1. A local AI model writes a short scene in Python.
2. The code is checked, then run without making a video. Every object on screen is measured.
3. If text overlaps, leaves the screen or is too small, the exact problem goes back to the model. The same happens if
   a caption or formula contradicts the picture, for example a wrong percentage. This happens up to 3 times.
4. The best version becomes the video. If no version runs, the model fills in a simple storyboard instead.

Videos can speak: choose one of 15 voices in 6 languages, and the captions are read aloud, offline. There are four
styles, over 1,500 colour drawings the model can use, and subtitle files. If you like, you check the storyboard first.

You can add pictures too. Crop your head out of a photo, call it "me", and ask for "me waving and explaining
gravity". The model only learns the name. The photo stays in your project folder.

## Try the app

You need Windows, Python 3.11 or newer, Node.js 20 or newer, 16 GB of memory and about 8 GB of disk space.

```powershell
python tools/setup_engine.py engine
cd apps/desktop; npm install; npm run build; cd ../..
python engine/serve.py
```

The app comes without an AI model. On the first start it offers the one that fits your PC (5.0 GB or 2.7 GB).
You can stop and continue that download at any time.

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

**Do not run code from people you don't trust with this version.** Model-written code is checked before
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
