# Status

Last updated on 26 December 2026. The [build plan](plan.md) lists all stages.

## Works

- Prompt to video inside the app with JanusCoder 8B and Qwen3.5 4B, on a laptop without a graphics card.
- Any video ratio from 1:2.4 to 2.4:1. Low, medium and high quality, and 1440p and 4K afterwards.
- Pictures that know their own facts: crossing points, atoms, chances, funnels. Captions take their numbers from them, and
  a check compares sums, percentages, crossings, rising or falling curves and counts with the picture.
- Changing words or ratio without the model. Asking for a change, trying again, stopping, older versions.
- Projects are folders the user places. Finished videos go into `output`. The app never deletes them.
- Pictures: a photo becomes the head of a stick figure that walks, waves, jumps, points and talks. Whole pictures work too.
- Starting without a model. The first screen downloads one, and the download survives a broken connection, a stop and a
  restart. Tested with a local copy of the model file, not yet over the internet.
- If every attempt crashes, the model fills in a simple storyboard. This saved 2 of the 27 videos in the last test, but
  neither was good.

## Decisions that differ from the plan

| Plan | Now | Why |
|---|---|---|
| SQLite | One `project.json` per project folder | Projects can be moved, copied and backed up |
| Tailwind | One plain style sheet | The app is small and this removes a dependency |
| Two general examples in the prompt | The two closest of 43 hand-made recipes | The 8B model adapts scenes well but invents geometry badly |
| Interface after stage 2 | Built early | Asked for, to test how easy the app is |

## Known limits

- Topics without a similar recipe often look weak, even if every check passes. "Why is the sky blue?" is an example.
- The automatic checks find layout problems, unreadable words, movements that go nowhere, videos with only words and
  scenes about something else. They cannot tell whether a topic is explained well.
- The fact check only covers what can be calculated. General knowledge is not checked. Letting the 8B model check its own
  captions was tried on 26 December 2026 and dropped: it called true sentences wrong and took 20 to 27 seconds per video.
- Model-written code is checked and runs with limited memory and no other programs, but the full Windows
  sandbox (no files, no network) from stage 2 is still missing. This has to be done before a public release.

## Not measured yet

- The comparison of kit, plain Manim and plan format. Only the kit has been tested on several prompts.
- The prompts of the test set whose results nobody has looked at yet.

## Consistency

Judged by looking at frames: facts correct, easy to read, matches the prompt.

| Run | Good videos | What it showed |
|---|---|---|
| 1, older version | 5 of 12 | Many faults that every automatic check had missed |
| 2, after the first fixes | 10 of 17 | 6 of 8 familiar prompts in the first round, but only 1 of 4 new ones |
| 3, current version | 13 of 27 | 9 of 15 for prompts that failed before, 4 of 12 for new ones |

The target is 80 percent, so this is not good enough yet. In run 3 every prompt was made three times:

| Prompt | Good | What went wrong |
|---|---|---|
| Circuit | 3 of 3 | |
| Company growth | 3 of 3 | |
| Water cycle | 2 of 3 | The simple storyboard invented numbers for a chart. Fixed after the run |
| Machine learning (new) | 2 of 3 | An arrow that points at nothing |
| Supply and demand | 1 of 3 | The caption names another crossing point than the picture |
| Hiring funnel (new) | 1 of 3 | Not drawn as a funnel, or numbers without names |
| DNA (new) | 1 of 3 | Boxes on top of each other, or every letter shown twice |
| Dice | 0 of 3 | One wrong result. Two showed 16.7 instead of 16.7%, fixed after the run |
| Carbon atom (new) | 0 of 3 | 4 electrons instead of 6 |

25 of the 27 videos had no layout problem left. Good layout is not enough:

- **Prompts with a ready-made building block work.** `loop` and `bars` gave 6 good videos out of 6 for the circuit and
  company growth prompts. Where the model has to invent the drawing, it mostly fails.
- **Numbers and facts in captions were the largest remaining problem.** The fact check was built after this run.

## Next

1. Judge run 4, which is running: nine new prompts written before the fact check and the new building blocks, and the
   five worst prompts of run 3.
2. Windows sandbox for model-written code.
3. Try the model download over the internet, the folder window and "Open project" in the app.
4. Tauri window and installer. Rust has to be installed first, ask before doing that.
