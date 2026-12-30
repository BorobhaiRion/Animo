# Research

The first three studies were written before the build plan and are kept as a record.
Where they disagree with the plan, the plan wins.

| Study | Covers |
|---|---|
| [01](01-web-app.md) | A free web app |
| [02](02-on-device.md) | Running the model on the user's own device |
| [03](03-desktop-app.md) | An install-and-go desktop app |
| [04](04-finds-to-build.md) | Libraries, similar apps, and which finds were built |
| [05](05-several-models.md) | Several models that take turns, speed, waiting times |
| [06](06-a-model-for-each-step.md) | Which model reads, plans and builds best, and what stronger PCs can use |
| [07](07-skills-and-libraries.md) | More skills, drawings and libraries for what our tests showed to be weak |
| [08](08-judging-videos.md) | Whether a small AI can tell good videos from bad ones, and what we built with it |
| [09](09-tables-and-figures.md) | How to show tables and figures, and Markdown files as input |
| [10](10-ways-to-explain-and-learning.md) | Ways to explain that a strong model thought up ahead of time, learning from the user, and bigger models on a small PC |
| [11](11-better-videos-for-free.md) | Libraries, trained models, free training and methods for funnier and clearer videos |
| [12](12-which-ai-writes-the-best-manim.md) | Four small AI models write plain Manim code, compared without knowing which is which |
| [13](13-several-animators.md) | Several animators in one video, humour and speed for a small AI |

## What changed afterwards

- **No accounts.** The app has no login, so the Google sign-in and Firebase parts no longer apply.
- **No Microsoft Store.** Releases go through GitHub.
- **Scene plans are not assumed to be better than code.** Studies 02 and 03 recommend that the
  model fills in a plan instead of writing code. A later
  [controlled comparison](https://arxiv.org/html/2610.32129v1) found the opposite for a 14B open
  model, so stage 1 measures both.
