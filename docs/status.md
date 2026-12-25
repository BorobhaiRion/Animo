# Status

Last updated on 26 December 2026. The [build plan](plan.md) lists all stages.

## Works

- Prompt to video inside the app with JanusCoder 8B and Qwen3.5 4B, on a laptop without a graphics card.
- Any video ratio from 1:2.4 to 2.4:1. Low, medium and high quality, and 1440p and 4K afterwards.
- Pictures that know their own facts: crossing points, atoms, chances, funnels. Captions take their numbers from them, and
  a check compares sums, percentages, crossings, rising or falling curves and counts with the picture.
- Changing words or ratio without the model. Asking for a change, trying again, stopping, older versions.
- Projects are folders the user places. Finished videos go into `output`. The app never deletes them.
- Videos that speak, with 15 voices in 6 languages, offline. The voice is a separate download of 127 MB.
- Over 1,500 colour drawings the model can use, four video styles, and subtitle files.
- The storyboard can be checked and changed before the video is made.
- The window is a chat: a message box with small menus for ratio, style, voice and length, and every version as an answer
  in the conversation. Ratio, style and voice change together in one step. A click on a caption jumps to its moment.
- Settings for the look of the app and for what new videos start with. Projects can be renamed and show a small still.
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
| Two general examples in the prompt | The two closest of 44 hand-made recipes | The 8B model adapts scenes well but invents geometry badly |
| Interface after stage 2 | Built early | Asked for, to test how easy the app is |
| Projects left, chat in the centre, video right | One conversation with the videos in it | People know it from ChatGPT, Claude and Gemini |
| A quick draft before the final video | The storyboard appears while the model writes | The scene is only complete shortly before the final video |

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
| 3, with pictures of people and a simple storyboard as fallback | 13 of 27 | 9 of 15 for prompts that failed before, 4 of 12 for new ones |
| 4, with the fact check and ready-made parts | 20 of 42 | 10 of 15 for the five worst prompts of run 3, which had 3 of 15 then. 10 of 27 for nine new ones |

The target is 80 percent for new prompts. **It is not reached.** Run 4 in detail, every prompt made three times:

| New prompt | Good | What went wrong |
|---|---|---|
| Three coins | 3 of 3 | |
| Gym membership | 3 of 3 | |
| Inflation | 2 of 3 | An arrow that starts from nothing |
| Oxygen atom | 1 of 3 | "Two electrons fill the outer shell." It has 6 |
| My week | 1 of 3 | A sum of 178 instead of 168. The second largest part called the biggest |
| Seasons | 0 of 3 | The axis is drawn upright, the Sun is missing |
| Vaccine | 0 of 3 | Circles that mean nothing |
| Parallelogram | 0 of 3 | The cut piece never makes a parallelogram |
| Caterpillar | 0 of 3 | Drawn as a stick figure |

| Prompt from run 3 | Before | Now | What went wrong |
|---|---|---|---|
| Hiring funnel | 1 of 3 | 3 of 3 | |
| Supply and demand | 1 of 3 | 2 of 3 | The two curves swapped |
| DNA | 1 of 3 | 2 of 3 | Half of the pairs never shown |
| Dice | 0 of 3 | 2 of 3 | "36 possible totals" instead of results |
| Carbon atom | 0 of 3 | 1 of 3 | One outer electron instead of four, and a shell called full that is not |

- **Ready-made parts decide.** New prompts that could use one: 8 good videos of 12. The others: 2 of 15.
- **Facts that can be calculated are now mostly right.** What remains are drawings the model has to invent.

Changed after run 4, and not measured yet: colour drawings, checks for the biggest and smallest part, the outer shell of an
atom, supply and demand and half-shown pictures. Simple sums are corrected without the model, and animals can no longer be
stick figures. The nine prompts are not new any more, so the next fair test needs new ones.

## Next

1. Write new prompts, then measure whether the colour drawings help. Then parts for geometry that is cut and moved, and for
   the Sun, the Earth and the Moon.
2. Windows sandbox for model-written code.
3. Try the model download over the internet, the folder window and "Open project" in the app.
4. Tauri window and installer. Rust has to be installed first, ask before doing that.
