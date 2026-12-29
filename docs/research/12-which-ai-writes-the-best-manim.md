# Which small AI writes the best Manim by itself?

Tested on 30 December 2026 on the test laptop, before we build a mode in which the AI writes the code.

**How:** four models wrote ordinary Manim code for the same 6 "how" and "why" questions. All had the same instructions and three examples, and two chances to repair what did not work. The videos were shuffled and scored from six pictures each, without the names: 0 is no video, 1 bad, 2 weak, 3 acceptable, 4 good.

| Model | Videos | Ran at the first try | Average score | Acceptable |
|---|---|---|---|---|
| JanusCoder 8B | 6 of 6 | 6 of 6 | 2.3 | 3 |
| Qwen3.5 4B, our main AI | 6 of 6 | 2 of 6 | 2.0 | 1 |
| Manimancer 4B, trained for Manim | 5 of 6 | 3 of 6 | 1.2 | 0 |
| AOS Qwen3 8B, trained for Manim | 5 of 6 | 1 of 6 | 0.8 | 0 |

**No video was good.** They are mostly plain rectangles, circles and lines on black. A chameleon was a triangle.

- **Code that runs is not a good video.** 22 of 24 ran, 4 were acceptable.
- **The two models trained for Manim were the weakest here.** Both sometimes copied the triangle of an example. Our instructions may suit them less than those they were trained with.
- **So the next test** gives the AI our drawings, layout and motion as tools that it may use in its own code.

Six ideas and one judge are few. The gap between the first two is too small to mean much.
