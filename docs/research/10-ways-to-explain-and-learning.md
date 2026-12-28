# Ways to explain, learning, and bigger models

28 December 2026. Three questions: can a strong model think ahead of time for the small one, can the app learn from its user, and how much would a bigger model help?

## Thinking ahead of time

The small AI writes good sentences but invents weak pictures. So a strong model (Claude) worked out how things can be explained at all, and what each way looks like.
The program draws them. The small AI only chooses one and fills in a short form.

| Way | Shows | For example |
|---|---|---|
| Look inside | Tiny parts that stand still, shake, mix or drift apart | Microwave, ice |
| Way | Something goes from station to station | Nerves, Wi-Fi |
| Mix | Two or three things become something new | Rust |
| Barrier | Something is held back or let through | Thermos |
| Forces | Two pushes against each other | Boat, balloon |
| Race | Two things, one faster | Lightning and thunder |
| Pressure | Particles on two sides of a wall | Tyre |
| Round trip | Something goes round and changes | Heating |

32 examples come with it. The closest ones are told with every question.

**Result on 12 new questions: 3 good with it, 1 without.** The style of the pictures shows which version is which, so the judge was not really blind, and 12 are few.
Good: dreams, mirror, microwave. What went wrong in the others:

- **The wrong way was chosen,** such as "look inside" for glasses, or a barrier for a zipper. This is the most common fault.
- **Wrong facts.** The form makes a wrong sentence look tidy. "Bees add water to nectar" would become a neat video.
- **Wrong pictures:** a human head for a match head, a blue drop for blood. These are fixed in the program.

**Texts as input:** the AI names the numbers of the key sentences, and each keeps its words and gets one picture. 2 of 5 videos were good and 1 acceptable. The version before had 0 of 10.
They all look alike, a row of circles that light up.

## Learning from the user

| Idea | Tried | Result |
|---|---|---|
| Train the AI again on the PC | No | Needs hours on a strong graphics card and hundreds of checked examples |
| A regression that guesses which plan people will like | On 52 judged plans, always tested on questions it had not seen | **No better than a coin** (area under the curve 0.5), with feedback on 8 videos or on 40. Dropped |
| Wrong pictures are remembered | Built | A fixed rule. It works from the first click |
| Liked plans become examples for similar ideas | Built | Not measured yet. In our tests, good examples helped more than rules |

Only plans that people liked are used. The AI's own opinion would let bad examples in, see [study 8](08-judging-videos.md).

## Bigger models on a small PC

Some models are squeezed until each number is only -1, 0 or 1.

| Model | Size | On the test laptop (16 GB, no graphics card) |
|---|---|---|
| Ternary Bonsai 2.5 27B | 7.7 GB | On the graphics chip, it filled the memory and was stopped. On the processor it read 3.2 and wrote 2.4 tokens a second, with 0.4 GB of memory left. The main AI reads 53 and writes 7. It did know that bees take water out of nectar, which the main AI got wrong. Its plans were not tested, because one would take many minutes |
| Ternary Nemotron 3.5 Lightning 30B-A3B | 9.5 GB | Only about a tenth of it works at a time, so it was fast on the processor: it read 31 and wrote 16.5 tokens a second. It left 0.6 to 1.2 GB of memory, with the browser closed |

**Nemotron's plans for the same 12 questions: none was good.** First it said that no way fits, 12 of 12 times, even for the microwave, where the main AI chose the right one.
Then it had to choose. Five plans were turned down by the program, because nothing useful could be shown with them. The others showed the wrong thing, such as a look into the glass of a mirror, or said the same twice.
It was used without long thinking, which the app cannot wait for, and in its most squeezed form. The full model may do better on a strong PC.

**So the main AI stays, and neither model is offered in the app.** A bigger model is not better by itself. What matters is how well it follows a form.
