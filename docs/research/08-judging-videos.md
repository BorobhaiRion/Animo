# 08: Can a small AI judge our videos?

27 December 2026. If a program could tell good videos from bad ones, the app could make several and keep the best one.
Measured on the test laptop, with videos that a person had already judged without knowing which version made them.

## What others found

| Source | What we take from it |
|---|---|
| [ManimCode](https://arxiv.org/abs/2611.08294) | A 4B model trained to write, judge and improve Manim videos. It looks at 8 pictures and always keeps the best version. Its weights are not public |
| [UnifiedReward-Flex 4B](https://huggingface.co/CodeGoat24/UnifiedReward-Flex-qwen35-4b) | An open model (MIT) that compares two videos and gives reasons. It was trained on realistic AI videos, not on drawings |
| [A benchmark of judges](https://arxiv.org/abs/2612.24019) | Large online models judge far better than open ones. Small differences are hard for all of them |
| [Visual feedback](https://arxiv.org/abs/2611.38442) | It helps weak results and can spoil good ones. So the best version has to be kept |

## Marks for one video

Our main AI, Qwen3.5 4B, gave 28 videos strict marks (9 good, 19 bad).

- It put a good video above a bad one in 68 percent of cases. Guessing gives 50.
- The number of mistakes it listed said nothing (51 percent). Some were right, others were invented.
- A mark below 3 found 9 of the 19 bad videos and hit 1 of the 9 good ones.

That is too weak to reject videos or to tell the AI what to repair.

## Two videos side by side

Eleven pairs, each with one good and one bad video of the same idea, in both orders, with 8 pictures from each film. A coin gets 11 of 22.

| Judge | Right | Picked the first video | Time for one answer |
|---|---|---|---|
| **Qwen3.5 4B, our main AI** | **18 of 22** | 11 of 22 | 1.4 minutes |
| UnifiedReward-Flex 4B | 16 of 22 | 15 of 22 | 3.8 minutes |
| Qwen3.5 9B | Not measured | | It ran out of graphics memory on the laptop |

Our main AI named the same video in both orders for 7 of the 11 pairs, and was right all 7 times. For the other 4 it changed its mind.
So its answer counts only if both orders agree.

### Checked again, because the first result looked too good

| Test with our main AI | Right | Both orders agreed |
|---|---|---|
| The first 11 pairs, 8 pictures from each film | 18 of 22 | 7 right, 0 wrong |
| The same pairs, only one picture for each sentence (3 to 5) | 14 of 22 | 6 right, 3 wrong |
| **14 other pairs from older videos, 8 pictures from each film** | **19 of 28** | 6 right, 1 wrong |

- **The pictures matter.** One picture at the end of each sentence hides what moves, such as rabbits that hop or stones that sink.
- The 14 pairs come from only 7 ideas, and they were sorted into good and bad before the AI saw them. Before the test we decided to
  take "Best of two" out again with fewer than 19 right. So it passed with nothing to spare.
- It misses many wrong facts. A video that says "40 + 56 + 14 + 58 = 178" won one of its two comparisons against a right one.

Pairs in which both videos are good or both are bad were not part of these tests.

## What we built: "Best of two"

A third way of working beside Thorough and Fast. The AI makes two different plans, the app makes a quick film of both, and the AI compares 8 pictures from each. The second
plan takes the place of the first only if it wins in both orders. Then the usual check follows, and only the better one is made in full quality.

In the first real run, "Why do cats always land on their feet?", the first plan stayed, although
the second was better: the first had a leg in the air and an alarm clock. The usual check noticed it, and a third plan became the video. It took 8:20 minutes. More than 4 of them went to the second plan,
the two quick films (14 seconds) and the comparison (168 seconds).

It cannot help if both plans are weak. It is a choice and not the standard, because it takes much longer.

## Can the main AI learn from the judged videos?

- **Yes, in a light way.** A plan that was judged good can become one of the example plans that the AI reads before it plans. Mistakes that come
  back become fixed checks of the program. That is how the 50 example plans and the rules came about, with a person as the judge.
- **Not by itself yet.** The comparison says which of two videos is better, not that it is good. If the app saved the winners alone, bad examples would
  get in as well.
- **Real training is out of reach here.** ManimCode used about 24,000 checked animations and 32 hours on four server graphics cards.

## DeepSeek Harness

[DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness) (MIT, August 2026) is a program that lets a model work as an agent with files, commands and the web.
It is not used here. [One test](https://jacar.es/en/deepseek-harness-dsh-local-model/) measured about 7,300 tokens of instructions before the work begins, which is over
2 minutes of reading on the test laptop. Its [safety notes](https://github.com/deepseek-ai/deepseek-harness/blob/master/SAFETY.md) say that it is experimental and must not be
treated as secure. It also needs Node.js, while our app needs nothing. For a small model, our fixed short steps fit better.
