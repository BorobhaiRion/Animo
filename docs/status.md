# Status

Last updated on 25 December 2026. The [build plan](plan.md) lists all stages.

## Works

- Prompt to video inside the app with JanusCoder 8B and Qwen3.5 4B, on a laptop without a graphics card.
- Any video ratio from 1:2.4 to 2.4:1. Low, medium and high quality, and 1440p and 4K afterwards.
- Changing words or ratio without the model. Asking for a change, trying again, stopping, older versions.
- Projects are folders the user places. Finished videos go into `output`. The app never deletes them.
- Pictures: a photo becomes the head of a stick figure that walks, waves, jumps, points and talks. Whole pictures work too.
- Starting without a model. The first screen downloads one, and the download survives a broken connection, a stop and a
  restart. Tested with a local copy of the model file, not yet over the internet.
- If every attempt crashes, the model fills in a simple storyboard. Tested with a scripted model, not yet seen with a real one.

## Decisions that differ from the plan

| Plan | Now | Why |
|---|---|---|
| SQLite | One `project.json` per project folder | Projects can be moved, copied and backed up |
| Tailwind | One plain style sheet | The app is small and this removes a dependency |
| Two general examples in the prompt | The two closest of 42 hand-made recipes | The 8B model adapts scenes well but invents geometry badly |
| Interface after stage 2 | Built early | Asked for, to test how easy the app is |

## Known limits

- Topics without a similar recipe often look weak, even if every check passes. "Why is the sky blue?" is an example.
- The automatic checks find layout problems, unreadable words, movements that go nowhere, videos with only words and
  scenes about something else. They cannot tell whether a caption is true or a topic is explained well.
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
| 3, current version | running | 5 prompts that failed before and 4 new ones, three times each |

The target is 80 percent.

## Next

1. Judge run 3, then fix what it shows.
2. Windows sandbox for model-written code.
3. Try the model download over the internet, the folder window and "Open project" in the app.
4. Tauri window and installer. Rust has to be installed first, ask before doing that.
