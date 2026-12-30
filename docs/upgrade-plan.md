# Upgrade plan

Written on 30 December 2026. Everything here is free: no paid service, no rented computer. The [older plan](#what-was-done-before) is below, with what came of it.

**The rule for every step:** we compare old and new videos of the same ideas without knowing which is which. What does not help is taken out again.


**Built since this plan was written (30 December 2026):** Free mode, in which the AI writes the whole scene as code, and people, animals and birds that really move. We looked at [Aseprite](https://github.com/aseprite/aseprite)
for sprites, but its licence does not allow giving it to others, and it is a program for drawing by hand. Our own characters need no download, stay sharp at any size and can take any pose.

## The new order: small AI, strong animators

The aim is a small AI that runs on any normal PC, and very good videos, both creative and educational. So each step moves work from the AI to the program. Why, and what we measured: [study](research/13-several-animators.md).

| # | Step | Why it helps | Passes if |
|---|---|---|---|
| A | **Built.** **A second animator.** Edge draws 3D worlds, Manim puts characters, labels and captions on top. Five worlds with 76 looks: space, inside the blood, the sea, weather and land, tiny particles | The largest gain in looks, no download, and no extra work for the AI | A video takes at most 15 seconds longer. Without a graphics chip, the app uses the drawings of today |
| B | **Built.** **The AI chooses a world and a few settings,** such as "space, Earth in the middle, the Sun on the left". The program checks that it fits the topic | Fewer words from the AI, so it is faster and makes fewer mistakes | 12 new ideas, judged blind: at least 3 more good ones |
| C | **Real physics** for falling, piling up, bouncing and swinging, and funny falls (pymunk, 0.4 MB) | Explains, and is funny by itself | Physics questions look right |
| D | **Livelier characters:** eyes that wander, overshoot, funny poses, a host who comments | Humour without any AI | People prefer it in pairs |
| E | **One planned joke:** first what everybody expects, then the twist, then the words | A 4B model did better this way in one small test | 8 Fun ideas, judged blind. Otherwise it goes out again |
| F | **Faster AI:** try the newer way of guessing words | Costs nothing to try | At least 10 percent faster, same answers |
| G | **Begun, 8 models built.** **Three.js** (MIT), in the same Edge window that draws the worlds: finished 3D models with real shadows, such as a heart, an engine or a house. One more creator around the [brain](architecture.md). 2.2 MB. We build the models ourselves, so there are no other licences | More kinds of things in 3D, without drawing each one with our own code | 10 models look right, and a video takes no longer than with a world of today |
| H | **Drawing styles:** made by hand and watercolour (Rough.js, p5.brush) | More variety | They look good in all shapes |

A and B come first, because they matter most. The stages below stay valid; steps 10 and 13 are now part of C and D.

## The goal

| | Now | Goal |
|---|---|---|
| Good videos from new ideas | About one in three | Two in three |
| Good Fun videos | One of 4 in a first small test | Measured first, then half |
| Time for a video on the test laptop | 3 to 7 minutes | 2 to 4 minutes |

## Stage 1: the program does more (no downloads)

| # | Upgrade | Mode |
|---|---|---|
| 1 | **Measure first:** 12 new ideas in each mode, judged blind. Without this, we would not know whether anything helps. **Begun:** 4 ideas in each mode, not blind | Both |
| 2 | **Comic timing:** a pause before the bang, a look into the camera, squash and stretch, a joke that comes back at the end. **Built,** except the last one | Fun |
| 3 | **Several jokes, one stays:** each speech bubble is written in three ways of being funny, and the program and the AI choose. **Tried and taken out:** the jokes no longer fitted what is seen ("I'm full to the brim!" became "Rustic? Really?"), and it took 35 to 70 seconds more in most videos | Fun |
| 4 | **More actions and places** for cartoons, such as falling asleep in class, a chase through the picture, rain, a stage | Fun |
| 5 | **Point at what matters:** everything that the sentence is not about steps back. **Built** for freely drawn scenes | Educational |
| 6 | **"Who is it for?"** Child, student or adult. It changes the words and how much is explained. **Built** | Both |
| 7 | **A recap** at the end: the three steps once more in one picture | Educational |
| 8 | **Small changes in Fast mode** use the new, exact way too | Both |
| 9 | **More ready-made explanations:** a balance, a cut through something, a family tree, before and after, a scale from tiny to huge | Educational |

## Stage 2: better things to show (small downloads, about 3 MB)

| # | Upgrade | Source |
|---|---|---|
| 10 | **A host:** Sprout points, wonders and comments. Its code is read first | MIT |
| 11 | **Science drawings:** about 500 for lab, cells and chemistry | Bioicons, only those free without naming the author |
| 12 | **Maps:** countries that light up, arrows between them | Natural Earth, public domain |
| 13 | **Real physics:** things topple, pile up, bounce and swing | pymunk, MIT |
| 14 | **Molecules,** drawn by the program | Ours |

## Stage 3: our own trained AI

**Tested first, 30 December 2026:** [two models that others trained for Manim](research/12-which-ai-writes-the-best-manim.md) did worse than our untrained ones.

The largest chance and the largest risk. [ManimCode](https://arxiv.org/abs/2611.08294) made our main AI much better at writing Manim by training it. We would train it for its real job: filling in our forms.

| # | Step | Passes if |
|---|---|---|
| 15 | An open model with a free licence writes 1,000 to 2,000 scripts and plans, on a free graphics card | |
| 16 | The program checks each one, and we look at 100 of them | 90 of 100 are right |
| 17 | Training on Kaggle or Colab, for free | The file fits into the app and is not slower |
| 18 | Blind test against the AI of today | At least 5 more good videos of 40 |

How it works, step by step and in simple words: [train.md](train.md).

It needs a free Kaggle or Google account of the owner, because no program may sign up for somebody. If ManimCode is published before that, we try it first.

## Stage 4: speed and 3D

| # | Upgrade | Note |
|---|---|---|
| 19 | **Shorter waits:** the AI writes less, and plans are checked while the next one is written | Most of the time goes into the AI, not into drawing |
| 20 | **Try ManimGX** with ten of our scenes | Draws on the graphics chip and can do 3D. Very new, and our camera would have to be rebuilt. Only if the pictures are the same or better |

## Stage 5: for everybody

| # | Upgrade | Needs from the owner |
|---|---|---|
| 21 | Test other languages, first Spanish, German and Bangla | |
| 22 | Two versions side by side: "Which one is better?" | |
| 23 | A hint before the start if an idea is hard | |
| 24 | Updates from inside the app | |
| 25 | Five to ten people without experience try the app | Friends who try it |
| 26 | Windows 10 and a PC with 8 GB | Such a PC, or somebody who has one |
| 27 | Free signing by [SignPath Foundation](https://signpath.org/terms) | An application, after the first release |
| 28 | The name: ask the Manim Community | The message |

## Order

Stage 1, then 2. A release after each. Stage 3 can begin while stage 2 is being built, because it runs on other computers. Stage 4 comes last, as it could break the most.

## Not planned

Online AI services, accounts, tracking, mobile, Mac and Linux. AI that makes film from text, because it cannot show exact labels and numbers. Why other finds were left out: [study](research/11-better-videos-for-free.md).

---

# What was done before

Written on 27 December 2026. It comes after the [build plan](plan.md) and starts from what our tests measured. Each step has to pass its test before the next one
starts. A change that does not help is taken out again, as happened with the strict brief and the search by meaning.

## Where we stand

| Measured | Result |
|---|---|
| Good videos from ideas nobody had tried | 9 of 28, then 8 of 24, then 6 of 20 |
| The same 14 ideas, counted as good if one of their two videos was | 7 of 14 |
| Time for a video on the test laptop | 1.5 to 5.5 minutes |
| Goal of the build plan | 80 percent good, 3 minutes |

The second line is the most useful one. The small AI often can make a good video, but not every time. The two videos of a pair were made in
slightly different ways, so this is a hint and no proof.

## What is up to date already

Checked on 27 December 2026: Manim 0.22.1, llama.cpp v1.2.0, Python 3.13.18, Typst, React, Vite, TypeScript and the drawings are the newest stable versions.
Newer ones exist only as previews. Two things to do:

- `actions/checkout` for our tests at GitHub: v5 to v7. Done.
- Manim 0.30: wait for the final version. Then draw all example plans with both versions and compare the pictures.

## Step 1: more good videos from the same AI

| Upgrade | Why | State |
|---|---|---|
| **a. Several plans, the best one wins** | [A study](https://arxiv.org/abs/2610.15372) on writing code: a 7B model with 8 tries matched or beat a 32B model with one, if the right try can be recognised | **Built.** Our AI cannot recognise it: it called 12 of 19 bad videos good. So the program looks for hard faults, such as missing drawings, forgotten numbers and colours, or nothing that moves. A plan with a fault is made again, up to three times, and the AI hears what was wrong. On 14 pairs of saved plans, this choice gave 5.5 good videos where chance gives 4.5 and a perfect choice 7 |
| **b. More example plans** | [ManimAgent](https://arxiv.org/abs/2606.30296): with 200 remembered lessons, 85 percent of first videos were good instead of 62, and a fixed collection of examples reached 83. It used a far larger AI, so we should expect less | **Built, from 20 to 50.** All were drawn and looked at. That showed five faults of the program, which are fixed |
| **Two videos, the better one stays** | A perfect choice between two videos would have given 7 good ones of 12 instead of 4.5 in the last blind test | **Built** as "Best of two". Our main AI judged better than a model made for judging, and chose the better video in 37 of 50 cases. Whether it really gives more good videos is not measured yet. Details: [study](research/08-judging-videos.md) |
| **c. Look at the layout while things move** | [EcoVid](https://arxiv.org/abs/2611.40472): checking 8 times a second found 94 percent of the faults, stills found 34 | **Put off.** None of the 28 judged videos was bad because of it. Their AI writes coordinates, our program does the layout |
| **d. Ready-made parts for how things work** | Rules for charts and timelines helped wherever they fit | **Eight are built,** see the [study](research/10-ways-to-explain-and-learning.md): 3 of 12 new questions were good with them, 1 of 12 without. The first two were pressure and a round trip. Offered as one more chart, the AI used them in 0 of 10 questions. With a short form of their own, it used them in 6 of 10 new ones, and 4 of 10 videos were good instead of 1. One pushed the wrong way, so each side now has its own amounts in the form |
| **e. Tables, figures and files** | People have data, and small AI models lose numbers | **Built.** The program does all of it: [study](research/09-tables-and-figures.md) |

**First measurement, 28 December 2026: 6 of 20.** The goal is missed. Requests with exact details went well (5 of 9), questions that begin with why or how did not (1 of 11).
More example plans and rules did not change that, so the next gain has to come from better explanations: ready-made parts for how things work (d), or a better planner (step 2).

**Goal of this step:** at least half of 40 new ideas good, judged without knowing the version. A run of 40 ideas takes about two hours on the laptop.

## Step 2: a better small AI, if there is one

| Model | Why | Status |
|---|---|---|
| [Nemotron 3.5 Bolt E4B](https://huggingface.co/unsloth/NVIDIA-Nemotron-3.5-Bolt-E4B-GGUF), about 5 GB | Gemma 4 E4B, trained further to follow instructions. Own licence (OpenMDW), to be read first | Can be tested now. Gemma itself was not better than our main AI |
| [Nemotron Dory 2.0 4B](https://huggingface.co/nvidia/NVIDIA-Nemotron-Labs-Dory2.0-4B-GGUF), 2.8 GB | 22 December 2026. Its makers report clearly better results than Qwen3.5 4B in most tests. English only, no eyes | Wait. llama.cpp does not support it yet ([open](https://github.com/ggml-org/llama.cpp/pull/32766)) |
| Ternary Nemotron 30B and Ternary Bonsai 27B, 9.5 and 7.7 GB | Large models made very small | **Tried, no.** Nemotron was fast, but none of its 12 plans was good. Bonsai is far too slow without a graphics card: [study](research/10-ways-to-explain-and-learning.md) |
| Loyal 6GB, a 27B model made very small | Good at following instructions | No. It needs a changed llama.cpp and is too much work for a laptop |
| Models trained for Manim on Hugging Face | They write code. Our AI plans, and the program writes the code | No |

A model has to beat Qwen3.5 4B on 20 new ideas. Without eyes, it can only plan, and the main AI still checks the pictures.

## Step 3: easier to use

| Upgrade | Note |
|---|---|
| Learning from the user | **Built:** thumbs under a video. A regression that guesses what people like was tried and dropped: it was as good as a coin |
| Two versions side by side, "Which one is better?" | Comes almost for free with step 1a. The choice stays on the PC |
| An honest hint before the start if an idea is hard for the AI | For example long texts or real people |
| Prompts in other languages, tested | We have not measured any language other than English |
| Try the app with 5 to 10 people who do not code | The build plan asks for it. No software can replace this |

## Step 4: a real installer

| Upgrade | Needs from you |
|---|---|
| Installer | Nothing. **Built** with the C# compiler that is part of Windows, so Rust and Tauri are not needed (`tools/build_installer.py`) |
| Updates from inside the app | |
| Signed files, so Windows does not warn | An application at [SignPath Foundation](https://signpath.org/terms), after the first release |
| Test on Windows 10 and on a PC with 8 GB | Another PC, or somebody who has one |

## Step 5: release 0.2.0

Update the draft, make the pictures and example videos new, and ask the Manim Community whether they are comfortable with the name.

## Not planned

Training our own model was left out then, because it seemed to need a rented graphics card. It is now stage 3 above.
