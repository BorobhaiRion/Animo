# Better videos for free

Researched on 30 December 2026: what could make the videos funnier, clearer and more often right, without paying for anything. Nothing here was installed or tried yet
unless it says so. The decisions are in the [upgrade plan](../upgrade-plan.md).

## Models that write Manim

| Find | What it is | For us |
|---|---|---|
| [ManimCode](https://arxiv.org/abs/2611.08294), November 2026 | Qwen3.5 4B, **the same model as our main AI**, trained on 24,034 checked animations with their mistakes and corrections. Scenes that could be drawn went from 53 to 97 percent on one test and from 82 to 97 on another. Its marks for quality rose from 2.5 to 2.9 and from 3.0 to 3.4 of 5 | **The recipe, not the model.** No model, data or code was published when we looked. Training took 32 hours on four large graphics cards, and it learned to write code, while our AI fills in forms |
| [ManimTrainer](https://arxiv.org/abs/2604.18364) | A study of 17 open models and nine ways to train and use them. Training and looking up the documentation both helped. The best was a 30B model | Too large for us. It confirms the recipe |
| [Manimancer 4B](https://huggingface.co/rachitgoyell/Manimancer-4B), 2.5 GB, Apache 2.0 | Qwen3 4B trained to write Manim code. No test results on its page | Could be tried as the writer in Fast mode. No reason to expect much |
| [Qwen2.5 Coder 7B manim](https://huggingface.co/mradermacher/Qwen2.5-Coder-7B-manim-GGUF) | Trained on code of 3Blue1Brown, which may not be used commercially | No |

About a third of the public Manim examples on Hugging Face do not even run, as the authors of ManimCode found. So more data is not the answer. Checked data is.

**What this means:** a 4B model gets clearly better if it is trained on good examples of exactly its job. Our AI's job is smaller than writing code: it fills in short forms, so it should
need far fewer examples. That is a guess until we have tried it.

## Training for free

- [Unsloth's guide](https://unsloth.ai/docs/models/qwen3.5/fine-tune) says that Qwen3.5 4B can be trained on free Google Colab notebooks and saved in the format our app uses.
- Kaggle gives [about 30 hours of graphics cards a week](https://aiagentskit.com/blog/google-colab-vs-kaggle-notebooks-free-gpu/) for free. It needs an account with a phone number, and the amount can change.
- The examples must come from a source that allows it. Answers of commercial AIs often may not be used to train other models, so an open model with a free licence should write them, and
  our program checks them: every drawing exists, the forces push the right way, something moves. People look at a part of them.
- Plans that users liked stay on their PCs. They are never collected.

## A faster engine

[ManimGX](https://github.com/academa-labs/manimgx) (MIT, with parts under other free licences) is a new engine with nearly the same commands as Manim, which draws on the graphics chip. Its makers measured
90 times the speed on a new Mac, and it can do 3D. There is a version for Windows and our Python.

It would not make videos 90 times faster here. Today a cartoon took about 200 seconds, and only about 20 of them were drawing. The rest is the AI. But checking a plan would cost almost
nothing, and real 3D would be possible. Our camera and backgrounds are built into the old engine, so the change is large. Version 0.1 is also very new.

## Funnier

| Find | Use |
|---|---|
| [HumorGen](https://arxiv.org/abs/2604.09629): six ways of being funny, such as absurd and cynical, gave better training data than a larger model or cleverer training | Write the jokes in different ways, and keep one |
| [RAGthoven](https://arxiv.org/abs/2607.13189): a planner, a writer, a critic and a judge were as good as one good question | Keep it short. No chain of AI steps |
| [Sprout](https://github.com/HamdiBarkous/Sprout) (MIT): a small character for our Manim version, with 14 expressions, that points, thinks and looks at things | A host in both modes |
| [pymunk](https://pypi.org/project/pymunk/) (MIT, 0.4 MB) | Things that topple, pile up and swing |
| Animation craft: a pause before the bang, a look into the camera, squash and stretch, a joke that comes back | Built into the program, so it always works |

## Clearer

| Find | Use |
|---|---|
| [Rules for teaching with pictures](https://www.unh.edu/teaching-learning-resource-hub/sites/default/files/media/2023-06/itow-research-based-principles-for-designing-multimedia-instruction-mayer.pdf): leaving out what is not needed helped in 18 of 19 tests, pointing at what matters in 26 of 28 | The program dims everything a sentence is not about |
| [Teaching Monster](https://arxiv.org/abs/2608.08852): AI teachers know the subject, but are far weaker at fitting it to the learner | "Who is it for?" |
| [Bioicons](https://github.com/duerrsimon/bioicons): 507 of its 2,804 drawings are free without naming the author | Lab equipment, cells, DNA |
| [Maps of all countries](https://github.com/topojson/world-atlas) from Natural Earth, under 1 MB | History and geography |

## Not useful

- **manim-physics** needs an older Manim and Python. **manim-Chemistry** brings pandas along. Molecules are simple enough to draw ourselves.
- **Outlines, Guidance, DSPy** make an AI fill in forms. llama.cpp already does that for us.
- **OpenMoji and most scientific drawings** want the author named in every video.
- **Skills for coding agents** are written for large models. We took what helped in an [earlier study](07-skills-and-libraries.md).
- **Wan 2.2** makes film from text. The small version needed about 12 GB of graphics memory in [one report](https://github.com/leejet/stable-diffusion.cpp/issues/942), and films cannot show exact labels and numbers.
