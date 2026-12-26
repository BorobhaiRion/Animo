# How Manim-Claw is built

Last updated in the night of 26 December 2026. The [build plan](plan.md) says why, this page says how.

## One window, one private service

```
Manim-Claw.cmd  ->  engine/app.py  ->  a window (Microsoft Edge without its bars)
                         |                    |
                         |                    v
                         |             apps/desktop  (React, the chat)
                         v                    |
                    engine/serve.py  <--------+   127.0.0.1 only, with a secret key
                         |
                    generator/studio.py        projects, versions, the line of waiting videos
```

- The service only listens on this PC. Every request needs the key from the start address.
- A second start brings the open window to the front. The app ends when its window is closed.
- Nothing people type leaves the PC. Spelling and writing help of the browser is switched off for that reason.

## From an idea to a video

There are two ways. People choose "Thorough" or "Fast" in the message box.

### Thorough: a team of models and a stage

| Role | File | What it does |
|---|---|---|
| Planner | `generator/planner.py`, `prompts/planner` | A general model. Writes the facts, then 3 to 6 steps: what comes on the stage, where it belongs, what happens, what is said |
| Artist | `generator/director.py`, `prompts/artist` | The coding model. Draws only what has no ready drawing, one small function per drawing, each tested alone |
| Checker | `generator/reviewer.py`, `prompts/reviewer` | The general model again, now with eyes. Looks at one picture per caption: what is seen, is the caption true, does the picture fit |
| Larger planner, optional | the same as the planner | Qwen3.5 9B. It only plans. If it does not fit into the free memory or stops, the main AI plans this video, and the app says so |
| Team | `generator/team.py` | Leads them. A step with a mistake is planned again once, and the better version stays |

The planner never writes coordinates or code. It says "house, right of bank" or "coins flow from bank to house".
`clawkit/stage.py` works out the rest: it finds the largest scale at which everything fits, keeps things apart, puts
labels where there is room, and lets the others move aside when something new comes. In tall videos, things that belong
next to each other may stand above each other.

Any topic is possible. There are ready drawings for about 1,300 everyday things, 42 of our own for explanations, such as
a solar panel or a water molecule (`clawkit_drawings.json`), simple shapes, charts, graphs and formulas.
`clawkit_words.py` finds them. If nothing fits, the planner looks for something close, then the artist draws it, and if
nobody recognises that drawing, a card with the name stands there.

Before that, `generator/director.py` corrects what small planners often get wrong:

- Points with coordinates become a graph. A caption with a calculation shows it, with a result the app worked out.
  "Four equal parts" shows a circle cut into four.
- If the facts of the plan contain a calculation and the video ends with another result, it is planned again.
- Lengths are drawn in proportion. "The plant" is one plant, whatever number the plan gave it.
- If a caption says that the Moon is between the Earth and the Sun, it stands there, whatever place the plan named.
- "Opposite the Sun" means the other side of the thing in the middle. A line "around" something is drawn as a ring.
- The same bee mentioned again moves, instead of a second one appearing. Of two towers, "the tower" is the last one.
- "The Earth turns" means that it spins, not that it becomes something else.
- Whoever acts without having come on the stage comes on by itself. The stage is never empty.

`tests/test_team.py` makes sure that these rules leave good plans alone.

It then turns the plan into ordinary Python that reads like the plan. That is why words, ratio and style
can be changed later without any model.

A request such as "make the virus red and bigger" goes to the planner again, which changes its own plan. If the plan stays
the same, the coding model tries to change the scene. If that changes nothing either, the app says so instead of showing
the same video again.

`generator/room.py` decides which models are in memory. With 16 GB they take turns, with 32 GB they stay side by side.
Before a model is loaded, the room checks that there is enough free memory. The larger planner is only loaded if 1.2 GB stay
free for everything else. Each model has one role in `models/registry.json`: `main`, `planner` or `artist`.

### Fast: one model in one go

`generator/pipeline.py`: the model gets the two closest of 44 example scenes and writes the whole scene. Problems go back
to it up to three times. This is also what happens if the team cannot make a plan.

## Testing a scene

`worker/run.py` runs a scene in its own process, with a limit on memory and time and no other programs.

`generator/sandbox.py` starts that process in a Windows AppContainer without any permission. It can read Windows, our Python, the
kit and the drawings, and write only into one folder in `boxes/`. Pictures and voices are copied in. Afterwards the app copies
out only the video, the stills and the result, never through a link, and throws the folder away. If Windows does not provide
the lock, nothing runs.

1. `worker/codecheck.py` allows only harmless commands.
2. The scene runs without drawing. `worker/inspector.py` measures every object: overlaps, edges, size, colour.
3. `worker/facts.py` compares captions with what charts, atoms and graphs know about themselves.
4. One still is drawn for each caption, for the checker. It contains no caption, because a model that can read "this is a
   bottle" says that it sees a bottle.

A worker that has already loaded Manim is always waiting, so a test takes about 2 seconds instead of 5.
A caption leaves together with its picture, so a new picture never stands under the sentence about the one before.

## Speed

- What a model works out while reading its instructions is saved in `memory/`. After a start it reads about 30 new words
  instead of thousands.
- A repaired step is mostly the same text, so llama.cpp guesses it from the conversation: about 24 instead of 4 words
  per second on the test laptop.
- The graphics chip reads the instructions. If its memory is full, the app waits, tries again, and only then works
  without it.

## First start

`Manim-Claw.cmd` looks for `.runtime/ready-…`. If it is not there, `tools/first-start.cmd` gets the private Python with the
tools that Windows brings along, checks its checksum, and `tools/setup_engine.py` does the rest. An interrupted first start
continues with the next double-click. The built window in `apps/desktop/dist` is part of the repository, so nobody needs
Node.js. A test fails if it does not belong to the source.

llama.cpp needs three files from Microsoft's Visual C++ runtime that a fresh Windows does not have. In that case the signed
copies that come with Python and numpy are placed next to it.

## Folders

| Folder | Belongs to | Contents |
|---|---|---|
| `CLAW_RUNTIME` | The app | Python, Manim, llama.cpp, drawings. An update replaces it |
| `CLAW_DATA` | The user | AI models, voices, settings, logs, memory. An update never touches it |
| The project folder | The user | One folder per project, finished videos in `output` |
