# Several animators in one video

30 December 2026. The goal: **a small AI that runs on any normal PC, and very good videos, both creative and educational.**

So the quality has to come from the program. The AI chooses and describes, and strong drawing programs do the rest. Manim is one of them, and it does not have to be the only one.

## The test: a 3D world and our characters in one video

Every Windows 10 and 11 PC has Microsoft Edge, and the app already uses it for its window. Edge can draw 3D with the graphics chip. We let it draw the Earth, the Sun and the Moon
picture by picture, each at an exact time, and gave the pictures to Manim as a background. Manim put a girl, her gestures, a speech bubble and the captions on top.

| Measured on the test laptop (Intel Iris Xe, no graphics card) | Result |
|---|---|
| Extra download | None |
| Start of Edge | 1.6 to 2.1 seconds |
| 854 x 480 | 240 pictures in 2.7 seconds, 89 a second |
| 1280 x 720 | 60 pictures in 1.2 seconds, 50 a second |
| The Manim part of a video of 11 seconds | 7.5 seconds |

What this does not show: a person wrote this scene, not the AI. A PC without a working graphics chip will be slower, and we have not measured how much.

## What came of it

The worlds are built, and the small AI (Qwen3.5 4B) chooses and writes them alone. On 30 December 2026 we made 12 new questions twice on the test laptop, once with worlds and once as before. The questions were
chosen because their topics could fit a world. For other topics nothing changes, except the background.

| Points from 0 to 4 | With worlds | Without |
|---|---|---|
| How does a volcano erupt? | 4 | 2 |
| What is a black hole? | 2 (made without a world) | 2 |
| Why do we get a fever? | 3 | 2 |
| Why does ice float on water? | 3 | 1 |
| How does electricity flow through a wire? | 3 | 3 |
| Why are there seasons? | 4 | 1 |
| How do vaccines work? | 4 | 3 |
| Why do we have high and low tides? | 2 | 1 |
| How is snow made? | 4 | 2 |
| Why does water boil? | 2 | 2 |
| What happens in a solar eclipse? | 2 (made without a world) | 2 |
| Why does the sky turn red at sunset? | 3 | 1 |
| **Average** | **3.0** | **1.8** |
| **Good ones (3 or 4)** | **8 of 12** | **2 of 12** |
| **Time for a video** | **93 seconds** | **126 seconds** |

One person judged, and could see which was which, because the looks are so different. Other work ran on the laptop at the same time. So the numbers are rough, but the distance is the largest of all our tests.
It is also faster, because choosing a look takes fewer words than describing a scene.

The black hole and the eclipse got no world, because the AI chose the same look for every sentence and the program refused that. Now the camera moves instead. Boiling water showed an orange solid, because there was no look for hot water. Now there is one.

**The brain** that chooses between the ways began with the right one for 24 of 32 questions it had never seen ([bench](../../bench/brain.py)). Most mistakes were words it did not know, and one was a real blunder: "a wave of the hand" led to the sea. It needs less than
a thousandth of a second and no AI.

## Animators

| Project | Licence | What it would add | Verdict |
|---|---|---|---|
| WebGL in Edge, with our own code | Ours | 3D worlds, light, water, fire, thousands of particles | **Build first** |
| [Rough.js](https://github.com/rough-stuff/rough) | MIT, under 9 kB | Drawings that look made by hand | Good, tiny |
| [p5.brush](https://github.com/acamposuribe/p5.brush) | MIT | Watercolour, pencil and hatching | Good, as a style |
| [Three.js](https://github.com/mrdoob/three.js) | MIT | 3D models, shadows, a camera that flies around things | Good, when we need finished 3D models |
| [pymunk](https://github.com/viblo/pymunk) | MIT, 0.4 MB | Things that really fall, pile up, bounce and swing | **Yes.** It runs inside our Python |
| [anime.js](https://github.com/juliangarnier/anime), [PixiJS](https://github.com/pixijs/pixijs), [Motion Canvas](https://github.com/motion-canvas/motion-canvas) | MIT | Movement and 2D effects | Not needed. We have both |
| [lottie-web](https://github.com/airbnb/lottie-web) | MIT | Plays ready-made animations | Later. The usual free animations have their own licence, which may not fit ours |
| [ranim](https://github.com/AzurIce/ranim) | MIT | A fast animator like Manim | No. Its makers call it unfinished |
| [GSAP](https://gsap.com/community/standard-license/) | Its own | Movement | No. Its rules do not seem to fit the GPL |
| [HyperFrames](https://github.com/heygen-com/hyperframes) | Apache-2.0 | Makes videos from web pages | We use its idea: every picture is asked for at an exact time. The program itself needs Node.js |
| Blender | Not checked, its pages could not be read | Film quality 3D | No. Too heavy for a normal PC |

## Humour

| Source | Finding | For us |
|---|---|---|
| [JokeSearch](https://github.com/rdksupe/JokeSearch) | A 4B model that first writes observations and a plan for the joke got 7.46 instead of 6.60 of 10. Only 12 jokes each, and an AI was the judge. No licence, so only the idea can be used | Try it: plan one joke, then write one joke |
| [Humor Mechanics](https://arxiv.org/html/2405.07280v1) | Associations first: 2.72 instead of 2.56 of 5, judged by people. The authors call this weak evidence | The same direction |
| [HumorGen](https://arxiv.org/abs/2604.09629) | A 70B AI agreed with people about which joke is funnier in only 58 percent of pairs | Fits our own test: letting a small AI choose the best of three jokes made them worse |

Timing and movement can be made funny without any AI. [LottieFiles' motion rules](https://github.com/lottiefiles/motion-design-skill) (MIT) have tables for this: how long, how much overshoot, how far apart.
[Sprout](https://github.com/HamdiBarkous/Sprout) (MIT) has 14 moods for Manim, and [Open Doodles](https://www.opendoodles.com) shows funny poses.

## Speed of the AI

- **A small helper model that guesses ahead: no.** For Qwen3.5 it made the AI [about half as fast](https://github.com/ggml-org/llama.cpp/issues/32776) on graphics cards.
- **Guessing from words that were there before:** we use the simplest way. Our engine has a newer one, `ngram-mod`. A test costs nothing.
- **Letting the form write its own fixed words:** a [new paper](https://arxiv.org/abs/2611.28349) reports 2.2 times the speed on a large graphics card. Our engine cannot do it yet.
- **Nemotron Dory 2.0 4B** still [does not run](https://github.com/ggml-org/llama.cpp/pull/32766) in our engine.
- The surest way: the AI writes less. Choosing a world and three settings takes far fewer words than describing a scene.

## Manim projects

- [Manim Extend Rainbow](https://github.com/rainbowyuyu/manim_extend_rainbow) (Apache-2.0) has code that appears line by line, and chapters. Useful for programming topics.
- [Manim Trainer](https://github.com/SuienS/manim-trainer): looking up the right Manim commands after an error helped models of 8B and more. Its licence forbids commercial use, so we take no code and no data from it.
- [MF_Algebra](https://github.com/TheMathematicFanatic/MF_Algebra): beautiful algebra, but the licence does not allow it in an app.

## 3D models with three.js, tried with the small AI

Eight new questions, one for each model. Qwen3.5 4B wrote each video by itself, in 54 to 81 seconds. One person judged, and it was not a blind test.

| Question | Points of 4 | What was seen |
|---|---|---|
| How does a petrol engine turn the wheels? | 3 | Right, but a label sat too low. Repaired |
| Why does my heart beat faster when I run? | 4 | |
| How does a door lock know the right key? | 4 | |
| How do trees get water up to their leaves? | 4 | The plant touched the title. Repaired |
| Why do my pupils change size? | 3 | The last step showed no movement. A look was added, now 4 |
| Why does a clock need gears? | 2 | Says that the small wheel moves the hands, which is too simple, and a label sat on the wrong wheel. Label repaired |
| Why does a torch go dark when the battery is empty? | 1 | The lamp shone while the words said that it goes dark. A look was added, now 4 |
| How does a rocket reach space? | 4 | |

What we learned: the AI chose well from the looks there were. Both weak choices came from a look that was missing. So more looks help more than a larger AI here.

## A larger, squeezed coding model: too big for 16 GB

[Drillable 3D](https://huggingface.co/drillable/Qwen3-Coder-30B-A3B-Instruct-3D-GGUF) (Apache-2.0, 7.0 GB) is Qwen3-Coder 30B with about half of its parts removed. We wanted to compare it with Qwen3.5 4B in Free mode.
On the test laptop with 16 GB it took about 8 GB while running. Less than 0.5 GB stayed free for 15 seconds, so our test stopped it while it was still reading the first instructions, at 52 tokens per second.
It made no video, so we do not know how good its Manim code is. It does not go into the app: a normal PC has no room for it. With 32 GB it could be tried again.

The numbers of other projects are their own. We did not repeat them.
