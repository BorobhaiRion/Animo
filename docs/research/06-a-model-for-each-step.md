# A model for each step

Written on 27 December 2026. Question: which open models understand a request closely, plan a scene and build it best on a PC
with 16 GB of memory and no graphics card, and what can stronger PCs use?

## The steps

| Step | What comes out | Who |
|---|---|---|
| 1. Understand | A strict brief: what is wanted, what must be shown, what to avoid, for whom. Up to 3 questions if something is unclear | A model, `generator/reader.py` |
| 2. Plan the scene | The picture that fits best, divided into 3 to 6 modules, in plain words. Compared with the brief by the program | A model, `generator/modules.py` |
| 3. Build | One module after the other as stage actions. Each is checked at once, and built again if it has a mistake | A model, `generator/modules.py` |
| 4. Set the stage | Places, sizes, scene code | The program, `generator/director.py`, `clawkit/stage.py` |
| 5. Check | Pictures compared with the brief and the captions | A model with eyes, `generator/reviewer.py` |
| 6. Make the video | The file | Manim |

## What is known

| Finding | Source |
|---|---|
| A 4B model trained for Manim renders 97 percent of its videos, the same model without training 31 percent. **The trained model is not published** | [ManimCode](https://arxiv.org/html/2611.08294), [its page](https://liang-zhengyang.github.io/manimcode/) |
| Large models often do not ask when a request is unclear. One 30B model silently guessed in 65 percent of the cases, and clear instructions cut that to 13 percent | [STAR-Clarify](https://www.preprints.org/manuscript/202611.2880), only read as a summary |
| Published scores for following instructions contradict each other. Granite 4.2 3B comes first in one and Gemma 4 E4B in another | [comparison paper](https://arxiv.org/html/2610.10118v1), [Gemma and Qwen](https://www.betterclaw.io/blog/gemma-4-vs-qwen-3-5) |

So we tested the small ones on our own task.

## Step 1: 30 requests

12 clear ones, 12 unclear ones such as "Explain transformers", and 6 with many details (34 in total).

| Model | Asks nothing if it is clear | Asks if it is unclear | Keeps the details | Seconds |
|---|---|---|---|---|
| **Qwen3.5 4B** | 14 of 14 | **11 of 12** | 33 of 34 | 13 |
| Gemma 4 E4B | 14 of 14 | 8 of 12 | 34 of 34 | 14 |
| Granite 4.2 3B | 13 of 14 | 5 of 12 | 26 of 34 | 9 |

The clear and unclear requests were written by us, and the instructions were improved once in between, so the numbers are a guide and
no exact measurement. A request without a subject, such as "compare them", is recognised by the program.

## Step 2: the same 16 briefs

| Model | Seconds for a scene | What we saw |
|---|---|---|
| Qwen3.5 4B | 49 | Knows less. A plane lands "with radar", a prime number is a dot beside a 7 |
| Gemma 4 E4B | 53 | One idea at a time, mostly right, and simple enough to build |
| Qwen3.5 9B | 79 | Knows more, but plans too much: a glowing cloud for the energy in a battery |

Gemma first needed 197 seconds. It set its answer out in many lines, which nobody sees. Forbidding line breaks made it three times faster.

## Step 3: Gemma's 16 scenes, built twice

Both models built the same scenes, and neither was clearly better in the still pictures. There is no exact count: the same assistant looked at them,
knew which model had made which, and the rules of the program were changed afterwards with the same 16 questions.

Most of what went wrong was no mistake of a model. The program did not understand it: "turns blue" became blueberries, two balls fell
one after the other, a timeline was three loose dots. These are rules now, with a test for each.

## The whole way: 15 questions that nobody had tried before

The questions were written down before the work began and not looked at until the code was finished.

| Reads and checks | Plans and builds | Good videos | Seconds for a video |
|---|---|---|---|
| Qwen3.5 4B | Gemma 4 E4B, in modules | 5 of 15 | 277 |
| Qwen3.5 4B | Qwen3.5 4B, in modules | 0 of 15, three came close | 189 |
| Qwen3.5 4B | Qwen3.5 4B, in one go, without step 1 | 5 of 15 | 138 |
| Qwen3.5 4B | Gemma 4 E4B, in one go, without step 1 | 2 of 15 | 165 |

The same code made all four. The AI assistant that also writes the code judged the frames and knew which model it was, and 15 questions are few.

Good with Gemma: the price of a shirt, Google Maps, lock and key, a tree, a black hole. Not good, for example: 7 times 8 showed one group of eight, and the
microwave was a card with its name. These questions have been seen now, so the next score needs new ones.

Good with Qwen in one go: vaccines, a black hole, Google Maps, a tree, leap years. Good with Gemma in one go: Google Maps, lock and key.
Modules did not help Qwen, which lost its overview. They helped Gemma, which then needed twice the time for the same number of good videos. So with the
main AI alone, the app plans in one go. Modules are used if another model plans or builds.

## Does the strict brief help the planner?

14 new requests, 8 questions and 6 with exact details, each made twice by Qwen3.5 4B in one go. The videos were mixed, and the judge did
not know which was which. The judge was the AI assistant that also wrote the rules, so people should repeat this.

| The planner gets | Good videos | Exact details kept |
|---|---|---|
| The request and the brief | 5 of 14 | 19 of 28 |
| Only the request | 4 of 14 | 24 of 28 |

One good video more or less is chance. The details speak against the brief, mostly because of the bar chart and the balloons. So the
planner gets the user's own words and the answers to our questions. The first step stays, because it notices what is unclear.

## For stronger PCs

The app lists models by what a PC needs. We have not made videos with the ones marked with a star, and the app says so.

| PC | Models |
|---|---|
| Any, from 8 GB | Qwen3.5 4B, Gemma 4 E4B (12 GB) |
| 16 GB | Qwen3.5 9B, Gemma 4 12B*, JanusCoder 8B |
| 32 GB, better with a large graphics card | Gemma 4 26B*, Qwen3.8 27B*, JanusCoder 14B* (24 GB) |
| 64 GB | Qwen4 35B* |

Names, sizes, checksums and licences come from the pages of the models on Hugging Face. All of them are under Apache 2.0. Left out: gpt-oss 20B,
because it always thinks first and that is slow without a graphics card, and Inkling 2 Mini, because it was
the slowest of three in a [test by others](https://nerdleveltech.com/local-llm-benchmark-inkling-qwen3-8-qwen4).
