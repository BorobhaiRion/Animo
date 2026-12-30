# How Manim-Claw is built

Last updated on 27 December 2026. The [build plan](plan.md) says why, this page says how.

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

There are four ways. People choose "Best of two", "Thorough", "Free" or "Fast" in the message box.

### The brain and the modules around it

`generator/brain.py` stands in the middle. Every way to make a video is a module that says how well it fits a question, from 0 to 10, and can make a plan. The brain begins with the best one. If its AI says
"this does not show the answer", if it stops, or if something the user asked for is missing, the next one gets its turn. What was tried and why is saved with each video (`team.json`).

The program ranks the modules and not the AI, because a small AI is good at filling in a form and bad at judging. "Best of two" asks another module for the second idea, so the two are really different.
A new way is one more class in `MODULES`. `PARTS` lists everything else around the brain: readers, writers, creators of pictures, checkers, voice, sound and memory.

`bench/brain.py` measures how often the brain begins with the right module, in a second and without any AI.

### Thorough: a team of models and a stage

| Step | File | What it does |
|---|---|---|
| Understand | `generator/reader.py`, `prompts/reader` | Turns the request into a strict brief: what is wanted, what must be shown, what to avoid, for whom. The brief itself is only used by the modules below, because the main AI kept fewer details with it. If a word has two meanings or something is missing, the user is asked first, with answers to click. The program adds numbers that the model lost, and recognises requests without a subject |
| Plan in one go | `generator/planner.py`, `prompts/planner` | **The normal way, with the main AI alone.** The planner gets the request in the user's own words, with the answers to our questions, writes facts, and then the whole plan as stage actions. It also changes finished plans |
| Plan the scene in modules | `generator/modules.py`, `prompts/scenes` | Only if people choose another model for planning or building. The picture that fits best, in 3 to 6 modules, in plain words. The program compares it with the brief. If something is missing, it is written once more |
| Build the modules | `generator/modules.py`, `prompts/builder` | The second half of that way. One module after the other: what comes on the stage, where it belongs, what happens. The model is told what is already there. The program checks each module at once, and one with a mistake is built again |
| 3D worlds | `generator/worldplan.py`, `generator/worlds.py`, `prompts/worlds`, `engine/worlds`, `clawkit/world.py` | Tried first if the words of the question lead to one of five worlds: space, blood, sea, land and weather, particles. The AI writes the sentences and chooses one ready-made look for each. See below |
| Ways to explain | `generator/mechanism.py`, `prompts/parts`, `clawkit/works.py`, `clawkit/explain.py` | For "how" and "why" questions. There are eight ready-made ways, thought up ahead of time by a strong model: a look inside, a way, a mix, a barrier, two forces, a race, pressure and a round trip. The AI chooses one and fills in a short form, or says that none fits. The program draws and moves everything. Otherwise the plan is made as usual. Why: [study](research/10-ways-to-explain-and-learning.md) |
| Fun | `generator/cartoon.py`, `prompts/fun`, `clawkit/story.py` | The fun mode. The AI writes a script: two to four characters, a place, and for each sentence who does what to whom, how they feel and what they shout. The program finds weak places in it, such as somebody who acts after exploding, and lets the AI write it once more. `story.py` gives things faces, bubbles and bangs, and moves them |
| Change | `generator/changes.py` | What the user wants to be different. See below |
| Learn | `generator/lessons.py` | What the user liked or called wrong. Wrong pictures become a card with the name, and liked plans become examples for similar ideas. Everything is in `app/lessons.json` |
| Choose the plan | `generator/team.py`, `faults` in `generator/director.py` | The program looks for hard faults: a thing without a drawing, a forgotten number, colour or quoted word, only one thing to see, nothing that moves. With a fault, the AI plans again and hears what was wrong, up to three times. The plan with the fewest faults wins. The AI itself is not asked, because it called 12 of 19 bad videos good |
| Compare two ideas | `second_is_better` in `generator/reviewer.py`, `prompts/reviewer/compare.md` | Only in "Best of two". There is a second plan, and the AI sees 8 pictures from a quick film of each. The second one stays only if it wins in both orders, because the place of a video can sway the AI. Why this works better than marks: [study](research/08-judging-videos.md) |
| Artist | `generator/director.py`, `prompts/artist` | The coding model. Draws only what has no ready drawing, one small function per drawing, each tested alone |
| Checker | `generator/reviewer.py`, `prompts/reviewer` | A model with eyes. Gets the request and one picture per caption: what is seen, is the caption true, does the picture fit |
| Team | `generator/team.py` | Leads them. A step with a mistake is planned again once, and the better version stays |

`prompts/planner/library.json` has 50 model plans for many kinds of questions. The two closest ones go to the planner with every request,
because small models learn more from a good example than from a rule. The builder sees the same plans as stage actions.

Each step can have its own model. People choose them in the settings, and "" means the main AI. If a chosen model does not fit into the
free memory or stops, the main AI does the step. How they were compared: [study](research/06-a-model-for-each-step.md).

In Thorough, no model ever writes coordinates or code. It says "house, right of bank" or "coins flow from bank to house".
`clawkit/stage.py` works out the rest: it finds the largest scale at which everything fits, keeps things apart, puts
labels where there is room, and lets the others move aside when something new comes. In tall videos, things that belong
next to each other may stand above each other.

**3D worlds** are drawn by Microsoft Edge, which every Windows has, with the graphics chip. It works in three steps:

1. The scene runs once without drawing. So the program knows at which moment each sentence begins (`exact` in `worker/run.py`).
2. `generator/worlds.py` starts Edge without a window and gives it our own page from `engine/worlds`, over an address on this PC with a secret in it. The page draws picture by picture and never looks at a clock, so
   the same job always gives the same film. It also says where each thing is in each picture (`spots.js`). Edge gets the names of ready-made looks and nothing that the user wrote.
3. The scene is filmed as always, in the sandbox. The film of the world lies behind everything (`clawkit/world.py`), and labels follow the things in it.

`looks.json` describes each look with numbers, and between two looks all numbers flow. A new look needs no code, only a few numbers. The first film of a world takes about ten seconds longer, because Windows prepares the
program for the graphics chip, and then remembers it. On a PC that cannot draw 3D, the video is made in the ways that follow.

**3D models** (`engine/worlds/models`) work the same way, but are built with [three.js](https://github.com/mrdoob/three.js), which has real light and shadows. Each model is two files: `heart.js` builds and moves it, and
`heart.json` says for which words it is, which looks it has, what can get a label, and shows the AI one example. Who adds these two files has added a model: the brain, the AI and the tests find it by themselves.
`kit.js` has the materials, the shapes and the light that all of them share.

All other videos in the style "night" stand in a studio (`studio.glsl`), one picture that is drawn once for each colour and size and then kept. It does not move, because then Manim would have to draw everything in front of it again
for every picture, which took twice as long.

People, animals and birds are not drawings but characters (`clawkit/cast.py`). A pose is a set of numbers, such as the angle of each arm, and the outlines
are worked out from it, so every pose can flow into every other. A small invisible frame inside a character goes wherever Manim moves it. For every picture of the
video, the scene calls `live`: the character sees how fast its frame moves and walks, runs or flies, and it breathes and blinks. So no other part of the app has to know that
it has legs. `doing_in` finds what somebody does in a sentence, such as "The cat sleeps", and they do it.

Any topic is possible. There are ready drawings for about 1,300 everyday things, 67 of our own for explanations, such as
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
- Dated dots beside a line become a timeline that grows. A label with a calculation becomes a formula.
- A thing that goes to the left or right looks there, and crosses the whole stage if it is alone. It stops in front of what it goes to.
- If a caption says that things fall and they only glow in the air, they fall, and the ground is below them.
- The same for balloons that float up. If "the water vapour rises", the water stays.
- Things drawn as "bar" with numbers become one bar chart. If a caption says who has the most, that bar stands out and the chart stays.
- A thing from the left and one from the right that drive towards each other meet once in the middle. A road below them is as wide as both.
- A "sad boy" gets a sad face. A sheet called "sky" in the background is left out. "Empty space" is no rocket.
- Ten dots called "0.2 days" are one dot. A crowd needs a reason: a number that somebody says, a plural, or particles.
- A wire between two things reaches both. Two things that go to the same side go at the same time.
- "Turns blue" paints it. "The lever turns down" does not look for a drawing of "down".
- "The finger touches the stove" moves the finger there. Rabbits that hop to the carrot stop at the carrot, not at "left".
- Boats that start next to each other sail apart. "Red boat" and "Blue boat" have their colours.
- A timeline that was asked for is one, and its dots carry the names of the events.
- A pie chart that was asked for with its numbers is made by the program if the plan has none. A clock called "9:15" shows that time.
- A chart stays while the text talks about it, and a timeline goes on in its place.
- Two things with the same name in one module are told apart by their labels.
- Whoever acts without having come on the stage comes on by itself. The stage is never empty.

`tests/test_team.py` makes sure that these rules leave good plans alone.

It then turns the plan into ordinary Python that reads like the plan. That is why words, ratio and style
can be changed later without any model.

Changes go through `generator/changes.py`. Before, the AI wrote the whole plan again for every wish, and a small model then copied the old plan or lost what was good about it. Now:

1. Clear words about the whole video, such as "slower" or "without labels", are understood without the AI. The scene says its pace itself (`self.pace(1.35)`), so it is only filmed again.
2. Otherwise the AI fills in a short form: is it a small change, or was the idea wrong? A small change is a list of edits such as "draw", "remove", "say" or "act". The form only allows the names of things that are in this video.
3. The program makes these edits in the plan. A ready-made explanation or a cartoon is changed in its own form and built again, so it stays what it was. What the program cannot do, the AI writes once more in the same form.
4. If the idea was wrong, there is a new plan. The AI hears what the user said, and things that the user named have to be in the picture.

`generator/room.py` decides which models are in memory. With 16 GB they take turns, with 32 GB they stay side by side.
Before a model is loaded, the room checks that there is enough free memory. The larger planner is only loaded if 1.2 GB stay
free for everything else. `models/registry.json` says for each model which steps it can do (`jobs`), how much of a PC it needs (`level`), and whether we have made
videos with it (`tested`).

### Free: the AI writes the scene

`generator/free.py`, `prompts/free`, `clawkit/free.py`. The same AI first writes the story in words: 3 or 4 sentences, and what each one shows. Then it writes the whole scene as ordinary
Manim code. `clawkit` offers what it cannot do alone, such as drawings, characters, sound waves, speech bubbles and captions that wait until they were read, but it may use everything in Manim.

The code runs in the sandbox without filming. If it fails, or if the program sees something wrong, the AI gets the exact message and corrects it, at most three times. The same mistake twice
means a new beginning with the hint to avoid it. If one instruction alone fails, the program takes it out. The best version is filmed. If none works, the video is made the Thorough way, and the app says so.

### Voice input

`Talk.tsx` records with the microphone and sends the recording to the app's own service. `generator/listen.py` turns it into 16 kHz sound and lets whisper.cpp write it down,
in a process of its own. Two things make it quick: Whisper only looks at the part where somebody speaks and not at 30 seconds, and it is told the language. A sentence then takes
1.5 seconds on the test laptop instead of 10. While somebody speaks, Whisper stays loaded (`Ear`) and goes over everything so far again and again, so words appear about a second
later and earlier ones get better. A last pass follows at the end. If it has fewer words than there were before, it listens once more and looks at everything, because Whisper sometimes
leaves out a sentence. If the loaded one breaks, a fresh one takes over. The recording is deleted at once. The app uses the same port every time, so the browser remembers that the microphone is allowed.

### Camera and motion

`clawkit/film.py` films the scene. The camera only changes how things are drawn: everything keeps its place, so the layout and the checks do not notice it, and what is
marked as `claw_fixed` (title and caption) stays where it is. Close to them, the picture fades out softly. `Film.on(things)` comes closer, `whole()` steps back.
The stage decides when, not the AI: once for each sentence at most, never twice for the same things, and never for tables. The ready-made ways to explain say themselves
where to look (`claw_aim`). The AI that checks the pictures always gets the whole picture.
`Alive` keeps some things moving a little while people read, and leaves them exactly where they were.
`clawkit/sound.py` works out every sound effect with a few formulas. `Scene.hear(name)` plays one, 16 decibels quieter while the voice speaks, and a drawing brings its own along once in a video (`sound.of`).
`enter`, `travel` and `become` give things their own way to appear, to go and to change, by the name of their drawing.

### Files and tables

`generator/pdf.py` turns a PDF into Markdown with [pypdf](https://github.com/py-pdf/pypdf). It runs in its own process with 2 GB of memory and 60 seconds at most, because a broken
file may never end. The size of the letters tells headings from sentences, and what stands on many pages is left out. `generator/data.py` reads Markdown, text and CSV files. It finds the tables, chooses the figure, works out the findings and writes the plan, without any model.
`clawkit/numbers.py` draws the table, the line through time and the bars side by side. If a file is mostly text, the AI only names the numbers
of the key sentences, and each one gets a picture (`points` in `generator/planner.py`, `from_points` in `generator/mechanism.py`). `look_into` in `generator/studio.py` tells the window what is in a file. The file is saved in the project folder. Why the AI does not touch the numbers:
[study](research/09-tables-and-figures.md).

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

- What a model works out while reading its instructions is saved in `memory/`, for each of its steps. After a start it reads about
  30 new words instead of thousands.
- Answers may not contain line breaks. Some models set them out in many lines, which took three times as long.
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

## Setup program

`tools/build_installer.py` makes `Manim-Claw-Setup.exe` with the C# compiler that is part of Windows. `installer/Setup.cs` copies the app, runs the first start,
and makes the shortcuts and the entry in the Windows settings. A list of its own files (`installed-files.txt`) says what an update replaces and what a removal
deletes, so other files in the folder stay. GitHub installs, starts, updates and removes the app on a fresh PC with every change.

## Folders

| Folder | Belongs to | Contents |
|---|---|---|
| `CLAW_RUNTIME` | The app | Python, Manim, llama.cpp, drawings. An update replaces it |
| `CLAW_DATA` | The user | AI models, voices, settings, logs, memory. An update never touches it |
| The project folder | The user | One folder per project, finished videos in `output` |
