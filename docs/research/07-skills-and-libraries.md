# Study 7: more skills and libraries

Made on 27 December 2026. The search started from what our tests showed to be weak, and leaves out what [study 4](04-finds-to-build.md)
already covers. Licences, dates and sizes come from the projects' own files on that day.

## What we tried, and what came of it

| Find | Result | Built in |
|---|---|---|
| [Health Icons](https://github.com/resolvetosavelives/healthicons), CC0 | Clear shapes for organs and medicine. We gave them natural colours | 33 drawings |
| [Flat Color Icons](https://github.com/icons8/flat-color-icons), MIT | Good for technical things: circuit, microchip, calculator | 16 drawings |
| [IconPark](https://icon-sets.iconify.design/icon-park/), [Meteocons](https://icon-sets.iconify.design/meteocons/) | Made of lines. The app only fills shapes, so most of each picture was missing | no |
| [Open English WordNet](https://github.com/globalwordnet/english-wordnet), CC BY 4.0 | Knows the electrical transformer. But "mouse" is also "a swollen bruise" there, the explanations are too long for buttons, and the AI model and the programming language Python are missing | no. We wrote our own list of 58 words with 2 to 4 likely meanings |
| [model2vec](https://github.com/MinishLab/model2vec) with [potion-base-8M](https://huggingface.co/minishlab/potion-base-8M), MIT, 30 MB | Tried on 75 descriptions without a drawing: a goose for "goosebumps", a pool ball for "grey goo", a hippo for "platform". Good and bad matches had the same marks. For choosing example plans it was different, but not better | no |
| [manim-extensions](https://github.com/ExploreMaths/manim_extensions), MIT | Not tried yet. Circuits, light through lenses, magnetic fields, gears. Only 7 months old with 5 stars, so single parts, each with a test | later |

Nobody had a transformer, piston, chromosome or mitochondrion, so we drew 15 things ourselves. Of 64 science and everyday words, 27 had a
drawing before and 47 have one now. The words were chosen by us, and some of the drawings were made because of them.

**The most useful result was a side effect.** Comparing the ways to choose an example showed that the 13 example plans had none for a chart, a
timeline, a story, shapes, a times table, a discount or keeping something warm. A request for a chart got an example about the price of pens. There are 20 plans now.

## Worth a test later

| Find | What for | Licence | Note |
|---|---|---|---|
| Short Wikipedia introductions from [Kiwix](https://download.kiwix.org/zim/wikipedia/) | Facts for the planner before it plans | CC BY-SA, 283 MB for the most read articles | Optional download. We found no proof that it makes a 4B model explain better, so test it first |
| [GEPA](https://github.com/gepa-ai/gepa) and [DSPy](https://github.com/stanfordnlp/dspy) | Improve our instructions automatically, for us and not in the app | MIT | Good in [its paper](https://arxiv.org/html/2507.19457v1), but not the best way in [a test with small models](https://arxiv.org/pdf/2607.24801). Needs many runs, too much for the test laptop |
| [SymPy](https://github.com/sympy/sympy), [Pint](https://github.com/hgrecco/pint) | Check harder sums and units | BSD | The app does simple sums itself |
| [Pymunk](https://github.com/viblo/pymunk) | Things that really bounce and collide | MIT | Also used by manim-extensions |
| [Game Icons](https://icon-sets.iconify.design/game-icons/) | Beehive, fossil, valve, tadpole | CC BY 3.0 | Each video would have to name the authors |

## Skills for coding assistants

These are instructions for large online models that write Manim code. The app cannot install them, and a 4B model could not follow them.
Their ideas are useful, and all four are under the MIT licence.

| Skill | Idea worth taking |
|---|---|
| [manim-explain](https://github.com/benjamin32561/ManimVideoGenerationSkill) | Question, wall, revelation: a video first asks something, shows why the obvious answer fails, then solves it. Every change belongs to the phrase that describes it |
| [3b1b-video-skill](https://github.com/devamsheth21/3b1b-video-skill) | Separate rules for teaching and for code |
| [explainer-video](https://github.com/PaulLemaistre/explainer-video) | The animation follows the time of each spoken word |
| [video-explainer-skills](https://github.com/badorcas/video-explainer-skills) | Automatic checks of layout and timing |

## Left out

| Project | Reason |
|---|---|
| [OmniSVG](https://github.com/OmniSVG/OmniSVG) | Draws from words, but needs [about 17 GB on a graphics card](https://svgmaker.io/blogs/best-free-ai-models-svg-generation-image-vectorization) |
| [StarVector](https://github.com/joanrod/star-vector) | No change since 2025, no version for llama.cpp found |
| [Megazeka-SVG](https://huggingface.co/pandakingpunc/megazeka-svg-GGUF) | Its author says it missed its goal: colours and places right, shapes not |
