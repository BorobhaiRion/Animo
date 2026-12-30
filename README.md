# Manim-Claw

Type an idea, get a Manim animation. Everything runs on your own PC: no account, no cloud, no coding.

> **Status: beta.** The app works on Windows and opens in its own window.
> In our last three tests, with 46 new ideas, about one video in three was good. Charts, timelines and exact requests work best,
> "why" and "how" questions often go wrong. Try again, ask for a change,
> and always check the facts before you share a video.
> See [docs/status.md](docs/status.md).
> Manim-Claw is an independent project. It is not made or endorsed by the Manim Community.

| Start with an idea | Get a video, then ask for changes |
|---|---|
| ![Start screen with a message box and three example videos on a black, starry background](docs/images/start.jpg) | ![A finished video about how a mirror works, with buttons to change it](docs/images/conversation.jpg) |

| Drop a PDF or a table on the box | Watch it being planned |
|---|---|
| ![A PDF in the message box, with ideas for videos to click on](docs/images/file.jpg) | ![A star turns while the AI plans the video](docs/images/making.jpg) |

## How it works

1. **A reader makes sure that the idea is clear.** If a word has two meanings or something is missing, the app asks up to three
   short questions, with answers to click. You can also let the AI decide, or switch the questions off.
2. **A planner thinks like a teacher.** It writes the facts first, then plans the video like a play on a
   stage: who comes on, where they stand, what happens, and one sentence for each step.
3. **A layout program sets the stage.** The planner only says "house, right of the bank". The program finds places
   where nothing overlaps and nothing leaves the screen, in wide, tall and square videos.
4. **Pictures come from a box of about 1,300 colour drawings**, and from charts, graphs and formulas. Calculations and
   sizes are worked out by the app itself. If no drawing fits, a second, optional model makes one.
   People, animals and birds are characters that walk, wave, talk and sleep.
   Questions about space, the blood, the sea, weather or particles get a **3D world**, and an engine, a heart, a lock, a plant, an eye, gears, a circuit or a rocket are **3D models** one can look into. The graphics chip draws them.
5. **A checker looks at every picture** and compares it with its sentence. A step with a mistake is planned again.
   With "Best of two", the app plans two different videos and keeps the better one. That takes about twice as long.

One small AI model does all of this. People with a stronger PC can choose another model for each step.

With **Free**, the AI writes the whole scene as code. That gives livelier and more unusual videos, but fewer of them work.

Nothing is limited to ready-made scenes. How it is built: [docs/architecture.md](docs/architecture.md).

**Educational or Fun?** One switch decides. Educational explains step by step, with a name on everything. Fun makes a cartoon with faces, speech bubbles and jokes, and the facts stay true.

![A cartoon with an angry rock, a dinosaur and a fainted plant, and below it a line that says what was changed](docs/images/fun.jpg)

**Not quite right? Just say so.** "Make the truck yellow" changes the truck and nothing else. "But I asked why" gets a new plan.

Videos can speak: choose one of 15 voices in 6 languages, and the captions are read aloud, offline. There are five
styles and subtitle files. If you like, you check the storyboard first.

**Have a PDF, a table or a Markdown file?** Drop it on the message box. The app reads it on your PC, shows what is in it, and makes a video with the table and the
figure that fits. The numbers are copied by the program, not by the AI.

**Rather speak than type?** Click the microphone. The words appear while you talk, and nothing leaves your PC.

You can add pictures too. Crop your head out of a photo, call it "me", and ask for "me waving and explaining
gravity". The model only learns the name. The photo stays in your project folder.

## Install

**New to this?** The [guide for beginners](docs/beginners-guide.md) shows every click, with pictures. The [install guide](docs/install.md) is shorter. In short: you need Windows 11
(Windows 10 should work too, but is not tested), 8 GB of memory (16 GB is better) and about 6 GB of free disk space. No other
program is needed.

1. Download `Manim-Claw-Setup` from [Releases](https://github.com/BorobhaiRion/Animo/releases). If there is none yet, the install guide
   shows how it works with the ZIP file.
2. Open it and click **Install**. It gets everything that the app needs (about 200 MB) and takes a few minutes.
3. Click **Download** in the app to get the AI (3.4 GB). You can stop and continue it at any time.
4. Type an idea.

Windows may warn you on the first start, because the file comes from the internet and is not signed yet.

| AI model | What it does | Download | Memory |
|---|---|---|---|
| Qwen3.5 4B, the main AI | Reads the idea, plans the video and checks the pictures. The app needs this one, and it is enough | 3.4 GB | 8 GB |
| Qwen3.5 9B, optional | Plans in more detail, and takes about twice as long for it. In a small test, 1 of 4 videos was clearly better | 5.7 GB | 16 GB |
| JanusCoder 8B, optional | Draws things that have no ready drawing | 5.0 GB | 16 GB |

You find the optional ones in the settings, under AI, sorted by how strong a PC they need. There are also larger ones for PCs with 32
or 64 GB of memory. The app marks those that we could not test ourselves. A larger model is slower and not always better: in our
tests on a laptop, [no other model beat the main AI](docs/research/06-a-model-for-each-step.md). If there is not enough free memory for
the one you chose, the main AI does its step.

**To remove the app,** uninstall it in the Windows settings. The AI goes too. Your videos stay: each project
is a normal folder, by default in `Documents\Manim-Claw`, with finished videos in `output`.

**To get a newer version,** download and open the new setup program. The AI and your settings stay. Set `CLAW_DATA` to keep models and settings in another place.

## For developers

After the first start, you can make a video without the app:

```powershell
.runtime\python\python.exe engine\make.py "Explain the Pythagorean theorem" --shape 16:9 --quality 720p
```

| Option | Choices |
|---|---|
| `--shape` | `16:9`, `9:16`, `1:1`, `4:5`, or any ratio such as `3:2` |
| `--quality` | `480p`, `720p`, `1080p`, `1440p`, `4k` |
| `--fps` | `30`, `60` |
| `--method` | `team` (Thorough in the app), `kit` (Fast) |
| `--model` | `qwen3.5-4b`, or `januscoder-8b` as artist or for `kit` |
| `--reader`, `--planner`, `--builder` | Another model for this step, such as `qwen3.5-9b` or `gemma-4-e4b` |

Every video has its source code: open the menu with the three dots under the video and choose **Save the code**. After a change, this
makes the video again, without the AI and in the same sandbox:

```powershell
.runtime\python\python.exe engine\render.py --quality 1080p "How a rainbow forms.py"
```

The app window is built from `apps/desktop/src` and the result is part of the repository. After a change, run this. It needs
Node.js 20 or newer:

```powershell
cd apps/desktop; npm install; npm run build; cd ../..
```

**How AI-written code is kept safe:** the app checks it first, then runs it in a Windows sandbox (AppContainer). There it cannot
open your files, use the internet or start other programs. If Windows does not provide the lock, nothing runs. The escape
attempts we test are in `engine/tests/test_sandbox.py`.

## Folders

| Folder | Contents |
|---|---|
| `engine/worlds` | 3D worlds, drawn by Microsoft Edge |
| `engine/clawkit` | Scene kit: layout, charts, graphs, moving characters, stick figures, drawings, styles, formulas without LaTeX |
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
