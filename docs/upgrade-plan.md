# Upgrade plan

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

Training our own model (needs a rented graphics card and hundreds of checked examples, and step 1b collects those anyway), online AI services, accounts,
tracking, mobile, Mac and Linux.
