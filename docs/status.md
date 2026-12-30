# Status

Last updated on 30 December 2026. The [build plan](plan.md) lists all stages.

## Works

- From an idea to a video in the app, on a laptop without a graphics card, with a small model (3.4 GB) that needs 8 GB of
  memory. A second, larger model is optional.
- **Thorough:** a planner writes facts and a play for a stage, a layout program finds the places, and a checker looks at
  every picture. A wrong step is planned again, and a plan nobody understands is replaced. See [architecture](architecture.md).
- **Unclear ideas are asked about first.** "Explain transformers" gets a question with answers to click. In a test, 11 of 12 unclear
  ideas led to a question, and none of 14 clear ones did.
- **A model for each step.** The settings list nine models by how strong a PC they need. Four of them were tried on the test laptop,
  and the app marks the others. The main AI does everything unless people choose otherwise.
- **Best of two:** two different plans, and the AI keeps the better one. It chose the better one in 37 of 50 cases in our
  [tests](research/08-judging-videos.md), where a coin gets 25. It takes about twice as long as Thorough, 8 minutes in the first real run.
- **Free:** the AI writes the whole scene as code. On 10 ideas made both ways, Free got 2.0 of 4 points on average and Thorough 2.2, and each was good where the other failed. One person judged, and could see
  which was which. Free takes about 2 minutes on the test laptop. Thorough stays the normal way.
- **3D worlds:** five of them with 76 ready-made looks. On 12 new questions for which they are made, 8 videos were good with them and 2 without, and they took 93 seconds instead of 126. One person judged, and could see which was which. See [architecture](architecture.md) and the [study](research/13-several-animators.md).
- **3D models:** engine, heart, lock, plant, eye, gears, circuit and rocket, with 51 looks, built with three.js. The small AI made 8 videos about them by itself. All 8 had the right model, 6 were good at once, and 7 were good after four repairs to the models. They took 54 to 88 seconds. One person judged, and it was not a blind test.
- **A brain** ranks the modules that can make a video, tries the best one first, and writes down why. It began with the right one for 24 of 32 new questions.
- **A studio** with light and depth stands behind every other video in the usual style, in five colours. It is drawn once and kept.
- **Moving characters:** 25 people, 20 animals and 11 birds that walk, run, fly and make 25 gestures, in Thorough, Fun and Free. They make a video livelier; whether more videos are good with them is not measured yet.
- **Fast:** one model writes the whole scene in one go, as before.
- Any topic: about 1,300 colour drawings, 67 of our own such as a solar panel, scenery, shapes, charts, graphs and
  formulas. What has no drawing gets the closest one with a label, a new drawing, or a card with its name.
- Captions with a calculation show it, points with coordinates become a graph, and lengths are drawn in proportion. The
  app does this itself, so it is right even if the model is not.
- Any video ratio from 1:2.4 to 2.4:1. Low, medium and high quality, and 1440p and 4K afterwards.
- Captions take their numbers from the pictures, and a check compares sums, percentages, growth, crossings and counts.
- A caption leaves together with its picture, so a new picture never stands under the sentence before.
- Changing words, ratio, style or voice without any model. Trying again, stopping, older versions.
- Asking for a change in plain words, such as "make the virus red and bigger". The AI only says what is meant, in a short form that knows the names of everything in the video, and the
  program changes exactly that. In a first test with 17 wishes, 16 were understood, and the last one, "remove step 3", now has its own rule. One change took 40 to 60 seconds on the test laptop, and a completely new plan as long as a new video.
- **Fun and educational.** Fun makes a cartoon with characters. The AI writes the script in a form, and the program draws and moves it. On 30 December 2026 we made the same 8 new ideas before and after the comic timing: 4 fun, 4 educational. Before, 2 were good, 3 acceptable and 3 bad. The timing helped the fun ones. The educational ones looked the same, because they all used ready-made explanations. One person's view of a few videos is no exact measurement.
- Several ideas can wait in a line. A progress bar uses the times this PC really needs.
- Projects are folders the user places. Finished videos go into `output`. The app never deletes them.
- Videos that speak, with 15 voices in 6 languages, offline. The voice is a separate download of 127 MB.
- Five video styles, and subtitle files.
- The storyboard can be checked and changed before the video is made.
- PDF, Markdown, text and CSV files, and tables pasted from a spreadsheet. The app finds the texts and tables in them, chooses the figure, and works out the highest,
  the lowest and the change. The AI never copies a number. See the [study](research/09-tables-and-figures.md).
- Eight ready-made ways to explain "how" and "why" questions. See the [study](research/10-ways-to-explain-and-learning.md).
- Voice input with Whisper, which writes while one speaks. In 8 conditions, such as noise, echo, a quiet microphone and quick speech, 95 to 98 percent of the words were right, and
  98.6 percent in recordings of 8 to 21 seconds. Rare words such as "mitosis" are its weak spot. In a first test, all 12 English recordings were understood, half of them with noise, and both noisy ones in Spanish and French had one small mistake each.
  One recording ends after 28 seconds, because words got lost in longer ones. A computer voice spoke all of this. One person has tried it with their own voice, and it worked well.
- Sound effects that the app works out itself, without any download. Their pitch, length and loudness are tested, but nobody has judged yet how they sound.
- A camera that comes closer, travels along and steps back, and motion that fits the thing: cars drive in, rabbits hop, a circle becomes a square. It is flat: there are no
  camera angles in 3D. Drawing a video takes 5 to 15 seconds longer on the test laptop.
- The app learns from thumbs under a video: wrong pictures stay away, and liked videos become examples. Whether the examples make videos better is not measured yet.
- A setup program with shortcuts, updates and removal. It is made with the compiler that is part of Windows. Tested on the test laptop: installing took 2:15 minutes
  with some files already there, the app started, and removing left nothing behind.
- Pictures: a photo becomes the head of a stick figure, or stands on the stage as it is. Photos can be dropped or pasted
  into the message box.
- The app opens in its own window with a double-click on `Manim-Claw.cmd`. A second start brings that window to the front.
- The window is a chat: a message box with small menus, and every version as an answer in the conversation. A click on a
  caption jumps to its moment.
- Nothing typed leaves the PC. Spelling and writing help of the browser is switched off for that reason.
- Starting without a model. The first screen downloads one, and the download survives a broken connection, a stop and a
  restart. Tested over the internet: a stopped download continued, and both files passed their checksum.
- **Nothing to install and nothing to type.** A double-click on `Manim-Claw.cmd` gets everything the app needs. Tested on
  Windows 11 with the ZIP file as GitHub makes it, in an empty folder with a space in its name, without Python or Node.js
  in reach. It took 88 seconds.
- **AI-written code is locked away.** It runs in a Windows sandbox (AppContainer) without personal files, internet or other
  programs. Tested with real escape attempts. It costs about 0.6 seconds for each check and 0.8 for each finished video.
- The source code of every video can be saved, changed, and made into a video again without the AI.
- An [install guide](install.md), and automatic checks on fresh Windows PCs at GitHub. The first start and all tests pass there
  on Windows Server 2022 and 2025. This check found that no formula could be drawn inside the lock on these versions, which is
  fixed (`engine/clawkit/typst_in_lock.py`). The AI itself is not a part of this check.
- A larger planner (Qwen3.5 9B) as an optional extra. If there is too little free memory, the main AI plans instead.
  In that fresh copy, one video with the main AI took 2:09 minutes and another one with the larger planner 4:09.
  Both had wrong or missing pictures. The rules were improved afterwards and the same plans drawn again.

## Decisions that differ from the plan

| Plan | Now | Why |
|---|---|---|
| SQLite | One `project.json` per project folder | Projects can be moved, copied and backed up |
| Tailwind | One plain style sheet | The app is small and this removes a dependency |
| Two general examples in the prompt | Fast: the two closest of 44 hand-made recipes. Thorough: three plans as examples | Small models learn more from examples than from rules |
| The AI writes the whole scene as code (still possible as Free) | Thorough: it plans a stage in words, and an algorithm does the layout | Models are good at saying where something belongs and bad at coordinates |
| Interface after stage 2 | Built early | Asked for, to test how easy the app is |
| Projects left, chat in the centre, video right | One conversation with the videos in it | People know it from ChatGPT, Claude and Gemini |
| A quick draft before the final video | The storyboard appears while the model writes | The scene is only complete shortly before the final video |

## Known limits

- **The small planner does not know everything.** It put the new moon on the wrong side of the Earth, for example. No
  check on this PC notices that, because the checker is the same model. Watch a video before you share it.
- Thorough takes 2 to 5 minutes on the test laptop. Most of it is planning (40 to 120 seconds) and looking (30 to 100).
- The coding model rarely manages a drawing that people recognise. Usually a ready drawing or a card with the name is used.
- In Fast, topics without a similar recipe often look weak, even if every check passes.
- The automatic checks find layout problems, unreadable words, movements that go nowhere, videos with only words and
  scenes about something else. They cannot tell whether a topic is explained well.
- The fact check only covers what can be calculated. General knowledge is not checked. Letting the 8B model check its own
  captions was tried on 26 December 2026 and dropped: it called true sentences wrong and took 20 to 27 seconds per video.
- The Windows sandbox does not hide everything: a scene could read Windows' own files and programs in `Program Files`. It has no way
  to send them anywhere. Blocking the internet needs the Windows firewall service, which is on by default.

## Not measured yet

- How good the larger models for strong PCs are. Two squeezed ones were tried on the test laptop, and neither helped: [study](research/10-ways-to-explain-and-learning.md).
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
| 5, one model (Fast), nine new everyday questions | 1 of 27 | It mostly runs without errors, but explains badly. This led to the team and the stage |
| 6, the team (Thorough), each once | 9 of 15 | 3 of 6 new questions that nobody had tried before. 6 of the 9 questions of run 5, but those were also used to improve the rules |
| 7, Thorough, 14 new ideas made twice, judged without knowing which way | 9 of 28 | 5 of 14 with a strict brief for the planner, 4 of 14 without. Exact details kept: 19 of 28 with it, 24 of 28 without. So the brief was taken out again |
| 8, Thorough, 12 newer ideas made twice, judged the same way | 8 of 24 | 5 of 12 with the new drawings, rules and the first 20 example plans, 3 of 12 with the version before. Too few to be sure of a difference |
| 9, Thorough, 20 newer ideas made once, with 50 example plans | 6 of 20 | 5 of 9 requests with exact details, but only 1 of 11 "why" and "how" questions. One version only, so the judge knew which it was |
| 10, Thorough, 10 new "how" and "why" questions about pressure and round trips, once with the new moving parts and once without | 4 of 10 with, 1 of 10 without | The parts were used in 6 of the 10. The judge could see which videos had them, so this was not blind |
| 11, Thorough, 12 new "how" and "why" questions, once with the eight ways to explain and once without | 3 of 12 with, 1 of 12 without | Good with them: dreams, a mirror, a microwave. The style of the pictures gave away which was which, so this was not really blind |
| 12, five texts as input | 2 of 5 good, 1 acceptable | 0 of 10 with the version before. Two had one wrong picture each |

The target is 80 percent for new prompts. **It is not reached.** Fifteen videos are also too few for an exact number.

Run 6 had the optional JanusCoder as artist and mostly familiar questions, so run 7 says more about a new idea.
The mistakes of run 7 led to about eight more general rules, and the plans were drawn again with them. That is no new measurement.
**Run 9 shows no progress we could prove.** About a third of the videos were good in run 7, 8 and 9, in spite of the new example plans and rules.
Good in run 9: a submarine, a bar chart, a timeline, a square and a circle, two fish, recycling glass. A video took about 3 minutes, from 1.6 to 6.5.
Close, with one clear mistake each: the balloon on the wall (a wrong fact), popcorn (drawn as a cloud), a train (clocks with the wrong time), trees (a wrong fact).
Not good: goosebumps, fridge, spider (a globe as its web), ears, key, lightning (a screw as its bolt), budget, pizza, a pie chart (a pie to eat), a bird (its nest was only a word).
The AI itself approved most of them. The mistakes that came from the program are fixed, and eight of the plans were drawn again without them. That is no new measurement.
Good in run 7: Wi-Fi and a triangle with a square (both times), 9 times 6, evaporation, a timeline, floating ships, rising bread.
Not good either time: a price with a discount, fireflies, a thermos, yawning, a bar chart, balloons, two cars.

Run 6 in detail. A video took 1.5 to 5.5 minutes on the test laptop, usually about 2:

| Question | Good | What went wrong, and what was changed afterwards |
|---|---|---|
| Soap, compound interest, Wi-Fi | yes | |
| Why a plane stays in the air | no | A bird's wing on a plane. There is a wing of our own now |
| What causes an earthquake | no | Tectonic plates drawn as dinner plates. The label decides now |
| How long light takes to the Earth | no | Saturn instead of the Earth. The name decides now |
| Slope, handshakes, plant, ice, recycling, average | yes | |
| What a bank does | no | A person stood on top of the bank. Who is beside something inside a building stands outside now |
| How the heart pumps | no | Labels ran over each other. Those without room are left out now |
| How a volcano erupts | no | The arrow for the pressure pointed sideways. Arrows follow the plan now |

The plans of the six weak videos were played again with these changes, and the mistakes were gone. That is no new
measurement: other questions will show other mistakes. Two earlier rounds with six new questions each, in the same night,
gave 1 of 6 both times, and each led to about ten general rules.

Run 4 in detail, every prompt made three times:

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

The next fair test needs new questions again, more of them, and people who did not build the app as judges.

## Next

The order and the tests for all of this are in the [upgrade plan](upgrade-plan.md).

1. Parts for geometry that is cut and moved, and for the Sun, the Earth and the Moon. A larger planner (Qwen3.5 9B) was tried
   on four questions. It took twice as long and was clearly better only once, so the 4B stays the standard and the 9B is an
   optional extra. Details are in the [study](research/05-several-models.md).
2. Try the app on a second PC, on Windows 10 and with 8 GB of memory. Try the folder window and "Open project".
3. Signed files, so Windows does not warn. The setup program does not need Tauri or Rust any more.
