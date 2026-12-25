# Study 2: running the AI on the user's own device

Checked on 25 December 2026. This adds to [study 1](01-web-app.md), which covered the web app.

## 1. Verdict

**Build a Windows desktop app first. Add mobile later, using the same design.**

| Path | Works? | Main reason |
|---|---|---|
| **Desktop app** | Yes, best choice | Fits stronger models, runs real Manim, no daily AI limit, nearly free to run |
| Web app (study 1) | Yes, good as a demo | Free, but limited to about 50 AI requests a day |
| Mobile app | Possible, but risky as a first version | Smaller models, heat, no confirmed way to run real Manim, store fees and rules |

It could also stand out. [Animo](https://animo.video/), the existing product, relies on Claude Code, Codex or its own paid plan. Yours would be free and work offline.

Nothing has been tested on a real device yet. That is phase 1 of the plan.

## 2. How the app would work

1. The user installs the app and can sign in through your website, which sends them back to the app.
2. The app checks the PC's memory and picks a model that fits.
3. It downloads the model once, straight from Hugging Face, so you don't pay for hosting it.
4. The user describes a scene. The model and Manim both run on their PC.
5. The app checks the layout, fixes problems, and shows the video.

**Make sign-in optional.** Local AI costs you nothing per user, so a login isn't needed to control costs. It only helps with syncing projects or paid features later.

## 3. Which models to use

| User's device | Model | Download | Rendered successfully* | Licence |
|---|---|---|---|---|
| PC, 8 GB memory | Qwen3.5-4B | 2.7 GB | 31% first try, 82% with a fix loop | Apache 2.0 |
| **PC, 16 GB memory** | **JanusCoder-8B** | 5.0 GB | **71% first try** | Apache 2.0 |
| PC, 32 GB or a large graphics card | Qwen3-Coder-30B | 18.6 GB | 66% first try, 89% with fixes | Apache 2.0 |
| Phone (later) | Gemma 4 E2B or E4B | 2.6 or 3.7 GB | Not tested on Manim | Apache 2.0 |

*ManimBench, from two papers with different setups. The compressed versions users download may score a little lower.

- **Start with JanusCoder-8B.** It had the best first-try score of the small, downloadable models I found. 16 GB is also the most common memory size in Steam's November survey, at 41%.
- **The best small model isn't available.** ManimCode 4B reached 97%, but I found no public download.
- **Weak PCs** can use the free OpenRouter option from study 1.

**Speed**
- Official Gemma 4 E4B figures are 17 to 25 tokens a second on a recent Intel laptop, and 10 to 25 on flagship phones.
- A typical scene is about 90 lines of code. I estimate 1 to 4 minutes per attempt on an ordinary laptop, plus rendering.
- That wait is the biggest user-experience risk, and another reason for the approach in section 4.

## 4. How to make the animations much better

Code that runs often still looks wrong. In [one benchmark](https://arxiv.org/abs/2605.19382), about 41% fewer scenes passed the layout check than ran successfully. Small models need the most help, so use these in order:

1. **Let the model plan, not code.** It fills in a simple scene plan, such as "title, then graph, then highlight the peak". Your app turns that into Manim using building blocks you have already tested. The output is shorter, so it is faster, and far less can break. *This is my main suggestion, and phase 1 should test it.*
2. **Place things on a grid.** The model picks a cell, not raw coordinates. [Code2Video](https://arxiv.org/abs/2510.01174) uses this method.
3. **Check the layout with normal code.** Measure whether objects overlap, leave the screen or are too small, then fix only those. In [one study](https://arxiv.org/abs/2607.18116), people preferred the checked version 84% of the time. It needs no extra AI model.
4. **Send errors back to the model**, up to 2 or 3 times, with the relevant Manim documentation.
5. **Make editing easy.** Let users change text, colours, speed and order without running the AI again.
6. **Train your own model later.** Free Google Colab can handle a small training run on Qwen3.5-4B. Do this only after collecting good examples, with users' permission.

Keep free-form Manim code as an "advanced mode" for scenes the building blocks can't make.

## 5. What to build it with

| Part | Choice | Why |
|---|---|---|
| App window | Tauri | Small, and the interface can be reused for web and mobile |
| Runs the model | llama.cpp | Supports Windows, Mac, Android and iPhone, and can force valid scene plans |
| Makes the video | Manim Community 0.22.1, bundled | Ready-made Windows packages exist for the main parts I checked |
| Formulas | Typst | No separate LaTeX install |
| Website and sign-in page | Cloudflare Pages | Free |

## 6. Costs and store rules

| Store | Cost | Watch out for |
|---|---|---|
| Microsoft Store | Free, including app signing for MSIX packages | Downloads outside the store can show security warnings |
| Google Play | $25 once | AI apps must follow its AI-generated content policy |
| Apple App Store | $99 a year | Rule 2.5.2 restricts apps that download or run code. Scene plans should be safer than generated code, but approval isn't certain |

## 7. The plan

| Phase | What we do | Move on when |
|---|---|---|
| **1. Test** | Run JanusCoder-8B and Qwen3.5-4B on your laptop with 20 prompts. Compare free-form code with scene plans | At least 14 of 20 look good, in under 3 minutes each |
| **2. First version** | Simple Windows app: type a prompt, get a video, save it. About 10 to 15 building blocks | It works on a PC with nothing pre-installed |
| **3. Better quality** | Layout checks, automatic fixes, editing tools, templates | Most scenes need no manual repair |
| **4. Release** | Website, optional sign-in, Microsoft Store | Real users finish their first video without help |
| **5. Expand** | Web demo, then Android, then iPhone. Voiceover and a custom-trained model | Based on what users ask for |

The targets in phase 1 are my suggestion. If the models miss them, we change the approach before building the app.

## 8. Other suggestions

- **Pick one audience first**, such as teachers or students making maths and science explainers. It keeps the building blocks focused.
- **Start with short scenes**, 10 to 30 seconds. Join scenes together for longer videos later.
- **Include ready-made examples** that work immediately while the model downloads.
- **Protect the user's PC.** In advanced mode, run AI-written code with no network and no access to personal files.
- **Choose a new name**, because Animo is taken by a very similar product.

## Main risks

| Risk | What to do |
|---|---|
| Too slow on ordinary laptops | Short scene plans, smaller model, cloud option |
| Large first download | Show examples meanwhile, allow pausing |
| Building blocks feel limiting | Add more based on real requests, keep advanced mode |
| JanusCoder is a niche model | Make the model easy to swap |

## Sources

- Model tests: [ManimCode paper](https://arxiv.org/html/2611.08294v1), [ManimTrainer paper](https://arxiv.org/html/2604.18364v1)
- Models: [JanusCoder-8B](https://huggingface.co/bartowski/internlm_JanusCoder-8B-GGUF), [Qwen3.5-4B](https://huggingface.co/unsloth/Qwen3.5-4B-GGUF), [Qwen3-Coder-30B](https://huggingface.co/unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF)
- Device speeds: [Gemma 4 E4B](https://huggingface.co/litert-community/gemma-4-E4B-it-litert-lm), [Gemma 4 E2B](https://huggingface.co/litert-community/gemma-4-E2B-it-litert-lm)
- PC memory: [Steam survey report](https://fosswire.org/news/steam-hardware-survey-november-2026-linux-ticks-up-on-steamo)
- Tools: [llama.cpp](https://github.com/ggml-org/llama.cpp), [scene plan enforcement](https://github.com/ggml-org/llama.cpp/blob/master/grammars/README.md), [Tauri with a local model](https://docs.liquid.ai/deployment/on-device/llama-cpp/desktop), [Unsloth training guide](https://unsloth.ai/docs/zh/mo-xing/qwen3.5/fine-tune)
- Stores: [Microsoft account](https://learn.microsoft.com/en-us/windows/apps/publish/partner-center/open-a-developer-account), [Microsoft signing](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/code-signing-options), [Google Play fee](https://support.google.com/googleplay/android-developer/answer/112622?hl=en), [Apple rules](https://developer.apple.com/app-store/review/guidelines/)
