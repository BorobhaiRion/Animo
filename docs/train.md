# Training our own Manim AI on Kaggle, for free

Written on 30 December 2026. This is a plan. **Nothing in it has been run by us yet.** Numbers with a source are linked, and everything else is marked as our choice or our guess.

## Explained like you're five

Our AI is like a clever child who has read many books but has hardly ever drawn an animation.

- **The model** is the child. Ours is called Qwen3.5 4B.
- **The dataset** is a stack of flash cards. On the front: "Show how rain is made." On the back: code that really makes that animation.
- **Training** means going through the cards again and again. Each time, the child guesses the back, looks at it, and gets a little better.
- **LoRA** is a thin notebook that the child writes in. The brain stays as it is, and only the notebook is new. So it fits on a small, free computer.
- **Render testing** means trying every card first. A card with a mistake teaches a mistake, so it goes into the bin.
- **Repair cards** show a broken drawing, what went wrong, and the fixed drawing. They teach the child to correct itself, and that matters most.
- **The exam** uses questions that were never on a card. Otherwise, the child could just remember the answers.
- **GGUF** is the small suitcase in which the trained child travels to your laptop.

Kaggle is the school. It lends us its strong computers for free, some hours each week.

## The short version

| Question | Answer |
|---|---|
| **Which model?** | [Qwen3.5 4B](https://huggingface.co/Qwen/Qwen3.5-4B), Apache 2.0. It is already the app's main AI, it can see pictures, and it runs on the test laptop |
| **Which method?** | LoRA in 16 bit with [Unsloth](https://unsloth.ai/docs/models/qwen3.5/fine-tune) (supervised training, "SFT"). Not 4 bit: Unsloth advises against that for Qwen3.5 |
| **Which data?** | Two free datasets, every example rendered first, plus our own cards for repairs and for the app's tools |
| **Which teacher?** | [Qwen3.8 27B](https://huggingface.co/Qwen/Qwen3.8-27B), Apache 2.0. It writes and repairs cards |
| **Where?** | Kaggle, two T4 graphics cards with about 15 GB each |
| **What does it cost?** | No money. A free Kaggle account with a verified phone number |
| **When is it a success?** | If it beats the untrained model, with the same retries, on ideas it has never seen |

## Why we think it can work

[ManimCode](https://arxiv.org/abs/2611.08294) did this with the same model:

| Qwen3.5 4B | Scenes that rendered | Quality, 1 to 5 |
|---|---|---|
| Untrained, one try | 7% | 2.3 |
| Untrained, with retries | 53% | 2.5 |
| Trained, one try | 64% | 2.8 |
| Trained, with retries | 89% | 2.9 |
| Trained with rewards on top, with retries | 97% | 2.9 |

Two lessons: **retries and training help each other,** and a scene that renders is not yet a good video. They used 24,034 checked animations and four large graphics cards for 32 hours. We have less, so we
should expect less.

## Step 1: accounts (you do this)

1. Create a free account at [kaggle.com](https://www.kaggle.com) and verify your phone number. That is said to be needed for graphics cards and for internet in a notebook.
2. You also need a Hugging Face account. Create a token there that may **write**.
3. Put the token into Kaggle under **Add-ons, Secrets**, with the name `HF_TOKEN`. Never paste it into a notebook, a chat or a file.

According to [this comparison](https://aiagentskit.com/blog/google-colab-vs-kaggle-notebooks-free-gpu/), Kaggle gives about 30 hours a week and 12 hours for one session. We could not confirm this on Kaggle's own
pages, so look at the numbers in your account.

## Step 2: collect the cards

| Source | Size | Licence | What for |
|---|---|---|---|
| [super-cleaned-manim-instruct](https://huggingface.co/datasets/DireDreadlord/super-cleaned-manim-instruct) | 4,100, and 450 to check with | Apache 2.0 | **Main part.** Each card has a plan first and then the code |
| [manim-sft-10k](https://huggingface.co/datasets/nabin2004/manim-sft-10k) | 10,000 | Apache 2.0 | More variety. It has 1,362 cards with corrected errors. It was never fully rendered, and some requests are in Chinese |
| Our own repair cards | about 1,500 (our choice) | Ours | Broken code, the error message, the fixed code |
| Our own tool cards | about 1,000 (our choice) | Ours | How to use the app's drawings, characters, camera and sounds (`clawkit`) |

**Not used for training**

| Dataset | Why |
|---|---|
| [ManimBench](https://huggingface.co/datasets/SuienR/ManimBench-v1) | Not for commercial use, and 100 of its tasks are a good exam |
| [ManimCE-Master-SFT](https://huggingface.co/datasets/PRB1/ManimCE-Master-SFT) | 24,000 cards from many sources, but no licence |
| [bespoke-manim](https://huggingface.co/datasets/bespokelabs/bespoke-manim) | No licence, and a commercial AI wrote its code. Such answers often may not be used to train other models |
| Anything with code of 3Blue1Brown | Not for commercial use |

The two free datasets are collections themselves, and their authors do not list every source. Before we publish a model, we look at that once more.

## Step 3: throw the bad cards away

In this order, because the cheap checks come first:

1. Keep requests in English.
2. Remove duplicates, and everything that looks like a question from our exam.
3. Does Python understand the code?
4. **Does it render?** With Manim 0.22.1, the same version as the app, in the sandbox, for at most 60 seconds.
5. Is anything outside the picture, or on top of something else? The app has a checker for this.
6. Is it a real animation, longer than 4 seconds, in which something moves?

Be ready to lose a lot. The authors of ManimCode found that [about a third](https://arxiv.org/abs/2611.08294) of public examples do not render. This step needs no graphics card, so it does not use up the weekly hours.

**Goal:** 4,000 to 6,000 clean cards. Better 3,000 good ones than 10,000 bad ones.

## Step 4: make our own cards

The teacher, Qwen3.8 27B, is too large for the laptop. Squeezed to 4 bit, it should fit on Kaggle's two cards together (our guess, to be tried).

- **Repair cards:** the untrained 4B model writes code for 2,000 ideas. Much of it fails. The teacher gets the code and the error and repairs it. Only repairs that render become a card.
- **Tool cards:** the teacher gets the description of our tools and writes scenes with them. Again, only what renders stays.
- **We look at 100 of them.** If more than 10 are wrong, we fix the instructions and start again.

## Step 5: a small rehearsal

First with **200 cards and 50 steps.** It should take less than an hour, and it answers four questions:

- Does it fit into the memory? Unsloth gives [10 GB for the 4B model](https://unsloth.ai/docs/models/qwen3.5/fine-tune), so one T4 should be enough. The second one stays free.
- How long does one step take? Then we know the time for everything: **steps × seconds for one step**. With 5,000 cards, 16 at a time, that is about 310 steps for each round.
- Does the file open in the app after the export?
- Does it answer sensibly?

Only if all four are fine, we use up real hours.

## Step 6: the real training

| Setting | Value | Why |
|---|---|---|
| LoRA rank, alpha | 32, 64 | As in ManimCode |
| Learning rate | 0.0001, falling slowly to zero (cosine) | As in ManimCode |
| Warm-up | 10 steps | As in ManimCode |
| Cards at a time | 1, collected 16 times | Together 16, as in ManimCode, but it fits into the memory |
| Rounds | 1, then 2 if it still gets better | Too many rounds, and it only learns by heart |
| Longest card | 4,096 tokens at first | ManimCode used 10,240. Our cards are shorter, and shorter is quicker |
| Precision | fp16 | T4 cards are said to be weak at bf16, which ManimCode used. The rehearsal shows whether it works |
| Learns from | Only the answers, not the questions | |
| Saves | Every 100 steps, to a private place on Hugging Face | A session can end at any time |

The heart of the notebook. It follows Unsloth's example and has not been run yet:

```python
from unsloth import FastLanguageModel
from trl import SFTTrainer, SFTConfig

model, tokenizer = FastLanguageModel.from_pretrained(
    "Qwen/Qwen3.5-4B", max_seq_length=4096, load_in_4bit=False, load_in_16bit=True)

model = FastLanguageModel.get_peft_model(
    model, r=32, lora_alpha=64, lora_dropout=0, bias="none",
    target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
    use_gradient_checkpointing="unsloth", random_state=3407)

trainer = SFTTrainer(
    model=model, tokenizer=tokenizer, train_dataset=cards, eval_dataset=check_cards,
    args=SFTConfig(
        per_device_train_batch_size=1, gradient_accumulation_steps=16,
        num_train_epochs=1, learning_rate=1e-4, lr_scheduler_type="cosine", warmup_steps=10,
        fp16=True, bf16=False, max_seq_length=4096, logging_steps=5,
        save_steps=100, output_dir="out", push_to_hub=True,
        hub_model_id="YOUR-NAME/claw-manim-4b-lora", hub_private_repo=True))

trainer.train()
```

`cards` has a column `text`: the question and the answer in the model's own chat format, with thinking switched off, exactly as the app will ask later. A different format is the most common reason why a trained
model suddenly seems stupid.

**Watch two numbers.** The training loss should fall. The loss on the check cards should fall too. If it rises again, the model has begun to learn by heart, and we stop.

## Step 7: pack it for the laptop

```python
model.save_pretrained_gguf("claw-manim-4b", tokenizer, quantization_method="q4_k_m")
```

This makes a file of about 2.7 GB, as large as today's AI. The part that sees pictures did not change, so the app should be able to keep using the one it has (to be checked).

## Step 8: the exam

Same ideas, same number of retries, and nobody knows which video is from whom:

| Who | Why |
|---|---|
| Qwen3.5 4B, untrained | Without it, we could not tell training from retries |
| The best ready-made model from our test | Perhaps we need no training at all |
| Our trained model | |
| Today's way with forms | The one to beat |

1. The 100 exam tasks of ManimBench: how many render?
2. 20 everyday ideas of our own: how many videos are **good**?
3. Its old jobs: can it still plan with our forms and look at pictures? Training for one job can harm others. If so, the app loads the trained model only for writing code.

**It passes if** at least 90% render with retries, and it has at least 5 more good videos of 20 than the untrained model.

## Step 9: only if step 8 went well

**Training with rewards (RL).** The model writes 8 versions, all are rendered, and the good ones count. In ManimCode, that brought the last 8 points, from 89% to 97%, but hardly better quality. It is slow and
hard to do on free cards, so it comes last or never.

## What can go wrong

| Problem | What we do |
|---|---|
| Out of memory | Shorter cards, 2,048 tokens |
| The session ends | Go on from the last save |
| It knows every card but nothing new | Fewer rounds, more different cards |
| It writes text instead of code | The chat format is wrong. Compare it with the app |
| It is no better than untrained | We keep today's way, and write down what we learned. No money is lost |
| ManimCode publishes its model | We test that first. It would save us most of this |

## Who does what

| You | Me |
|---|---|
| Accounts, phone number, tokens | The notebooks, cleaning, our own cards |
| Click **Save & Run All** and look in now and then | Settings, the export, the exam |
| Judge some videos | Put it into the app, if it is good |

## Order

1. Test the ready-made models (running now).
2. Free mode in the app: write, render, look, repair. Training is worth little without it.
3. Clean the two datasets.
4. Rehearsal with 200 cards.
5. Our own cards, then the real training.
6. The exam.
