# Several models, faster and more accurate

Written in the night of 26 December 2026. Question: which algorithms, app structure and interface ideas make the
videos more accurate and the work faster, without training a model?

## Why not fine-tuning

| Finding | Source |
|---|---|
| An 8B coding model went from 67 to 69–72 percent videos that render. One repair round added more than training did | [ManimTrainer](https://arxiv.org/html/2604.18364v1), figures from a summary of its tables |
| A 4B model went from 82 to 97 percent with repairs, after about 24,000 example scenes and 32 hours on four professional graphics cards | [ManimCode](https://arxiv.org/html/2611.08294v1), hardware from a summary |
| At least 100 examples, better over 1,000 | [Unsloth](https://unsloth.ai/docs/get-started/fine-tuning-llms-guide/datasets-guide) |

In our own test, 21 of 27 first attempts ran cleanly, but only 10 of 27 videos were good. The code is not the main
problem, the explanation is. Training would also have to be repeated whenever the kit changes.

## One model plans, one writes, one checks

| Finding | Source |
|---|---|
| Planner, Coder and Critic for Manim videos. Without the planner the teaching score fell from 82 to 41, without the critic to 61 | [Code2Video](https://arxiv.org/html/2510.01174v1), figures from a summary of the ablation table |
| On ordinary code tasks, planning first made a coding model worse, and reviewing afterwards helped | [Review Beats Planning](https://arxiv.org/html/2603.03406), one author, not peer-reviewed |
| Pictures checked at the start, middle and end of each step, then at most one repair | [OmniManim](https://arxiv.org/html/2605.15585v2) |
| Yes-or-no questions are judged more reliably than one overall mark | [PresentBench](https://arxiv.org/html/2603.07244v1) |

The two first findings contradict each other, so the split is tested here before it goes into the app. See
[status](../status.md).

What we took from this:
- The planner writes facts first, then what is seen and what is said in each step. It never writes code.
- The checker gets one picture for each caption. It says what it sees before it answers yes-or-no questions.
- The pictures come from the quick test run, so a mistake is found before the slow rendering.
- One repair round for the checker, not more.

## What our own tests showed

| Tried | Result |
|---|---|
| The coding model gets the plan and writes the whole scene | Dropped. Layout mistakes stayed, because a model has to guess coordinates |
| A small coder writes the scene step by step, module by module | Dropped. Over 9 minutes for one video, and the drawings were not recognisable |
| The planner describes a stage in words, an algorithm does the layout | Kept. No overlaps, any topic, and the plan is ready in 40 to 80 seconds |
| The coding model draws what has no drawing | Kept, but only once per video and only if the checker recognises it. In our test it managed 1 of 3 simple things |
| The checker sees pictures with their captions | Changed. It read the caption and said it saw that. Loose shapes under "a plastic bottle with a blue cap" were "a plastic bottle with a blue cap" to it |
| The checker sees pictures without any words | Kept. It then rejected all 6 bad drawings and accepted the good one |
| Telling the checker what a drawing should be, then asking if it is recognisable | Changed. It agreed too easily. Now it first says what it sees, and that is compared afterwards |
| The coding model changes a finished scene | Changed. Asked to make the viruses red, it gave the same code back. Now the planner changes its plan |

Simple rules turned out to help more than another model:

- Two dots called "(1, 2)" and "(3, 6)" become a graph with the line and both distances.
- A caption with a calculation shows that calculation. The app works out the result itself, so it is right.
- Things labelled with a length, such as "5 cm" and "14 cm", are drawn in that proportion.
- The last word says what a thing is. Before, a solar panel became a sun and a traffic light a car.
- The checker is told what moves, because a still picture cannot show it. Before, it turned down good plans.
- The result of the last calculation is compared with the end of the video. One plan had the right calculation for ten
  handshakes and then said five.
- 42 drawings of our own for things that explanations need and no emoji shows.

## Speed

| Idea | Effect | Status |
|---|---|---|
| Save what a model has read of its instructions to disk ([llama.cpp](https://github.com/ggml-org/llama.cpp/discussions/13606)) | After a start, the model reads about 30 new words instead of thousands | Built |
| Guess repeated code from the examples (n-gram decoding, already used in one form) | Repairs run at about 24 instead of 4 words per second, because most of the text stays the same | Built |
| A small draft model for the 8B model | Reported up to 1.7 times faster for code, best case | Needs a download of about 0.5 GB |
| Draw only one still per caption before rendering | Drawing them costs almost no time. Looking at them takes 30 to 60 seconds | Built |
| Keep a worker ready that has already loaded Manim | A test takes 2.3 instead of 5.3 seconds | Built |
| Choose a ready drawing with a list of allowed names | 4 to 9 seconds instead of about 60 for a new drawing | Built |

## Interface

| Rule | Source | What we do |
|---|---|---|
| Tasks of 1 to 10 minutes need a progress indicator and a clear way to stop | [Slow AI](https://www.uxtigers.com/post/slow-ai) | Progress bar from this PC's own times, stop button |
| Give a time range, not an exact point | same | "About 2 minutes left" |
| Show the place in the line | same | Ideas wait in a line and start by themselves |
| Show partial results | same | The storyboard appears step by step |
| Over 3 seconds: a bar or text that reassures. One indicator, not several | [Fluent](https://fluent2.microsoft.design/wait-ux) | One bar below one frame |
| Past tense when something is finished | same | "Video saved" |

## Result

One model alone made 1 good video of 27 for nine new everyday questions. The team made 3 of 6 for new questions and 6 of 9
for the same nine, which had also been used to improve it. Details are in the [status](../status.md).

What still goes wrong is mostly knowledge and choice of pictures, not code: the new moon on the wrong side, or an example
that explains little. The checker is the same small model, so it does not notice wrong facts.

## A larger planner: Qwen3.5 9B

A small test on the 16 GB laptop: the same four questions for both planners, one plan each. The 4B stayed the checker.

| | Qwen3.5 4B | Qwen3.5 9B |
|---|---|---|
| Time for a plan | 38 to 58 seconds, 48 on average | 82 to 113 seconds, 96 on average |
| Lowest free memory | 3.5 GB | 1.9 GB |
| Solar eclipse | The Moon left the line at the important moment, our layout mistake | Better: shadow on the Earth and a person in it |
| Phases of the Moon | Vague | Better text with new moon and full moon, but both on the wrong side |
| Summer and winter | Hard to understand | More detail, still hard to understand |
| 25 percent off 80 dollars | Right | Right |

- **An extra, not the standard.** It takes twice as long and leaves little memory. Only one of four videos was clearly better.
  People can download it in the settings. It is only loaded if 1.2 GB of memory stay free, otherwise the 4B plans.
- **A different model as checker did not help.** The 4B approved the 9B's Moon video and described the new moon as being
  between the Earth and the Sun, although the picture showed it on the other side.
- **Rules helped both planners.** If a caption says that something is between two others, it stands there now. Moving
  "between" two things works, a shadow lies on the Earth and stays dark, and nobody starts where they are about to go.

Four questions are too few for a score. They only show that a larger planner alone does not solve the problem.

## Needs a decision

- A draft model for more speed (about 0.5 GB download).
- Whether PCs with 32 GB of memory should get the 9B as the standard planner. That needs a larger test on such a PC.
