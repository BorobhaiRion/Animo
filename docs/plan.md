# Manim-Claw: build plan

A free, open-source Windows app. The user types an idea in a chat and gets a Manim animation, made on their own PC.

## 1. Context

**Why:** you want a professional public release that people with no coding experience can use, with nothing to set up.

**Your decisions**

| Topic | Decision |
|---|---|
| Name | Manim-Claw (unused on GitHub, npm and PyPI) |
| Licence | GPL-3.0, on GitHub |
| Accounts | No login, no Microsoft Store |
| First platform | Windows |
| First audience | Maths and science, plus general explainers |

**What this research corrected**

| Earlier idea | Now |
|---|---|
| The AI fills in a scene plan instead of writing code (my main suggestion) | **Not safe to assume.** In a [controlled test](https://arxiv.org/html/2610.32129v1) with a 14B open model, only 17% of plan-format results passed every check, against 62% for ordinary code. The test used web animations, not Manim. A [narrower study](https://arxiv.org/html/2605.12159) on algorithm animations found the opposite. We test it ourselves in stage 1 |
| Gmail sign-in, Microsoft Store | Removed |

## 2. Preventing bad animations

Working code is not enough. Common failures are overlapping text, objects off screen, leftovers from the previous step and wrong sizes. Every video goes through these gates:

| Gate | What it does |
|---|---|
| 1. Brief | Turns the prompt into a topic, length, shape and one idea per step. Says so when Manim is the wrong tool |
| 2. Storyboard | Shows short step cards, which the user can edit or accept |
| 3. Scene kit | The AI writes ordinary Python using our small helper library. The kit controls positions, text size, colours and clearing old objects |
| 4. Code check | Allows only approved commands. Blocks files, network and system access |
| 5. Dry run | Runs the scene without making a video and measures every object for overlap, cut-off and tiny text |
| 6. Repair | Sends exact problems back to the AI, up to 3 times, and keeps the best version |
| 7. Draft | Fast 480p preview, then the full-quality render |

- Gate 5 follows a [published method](https://arxiv.org/abs/2607.18116) whose results people preferred over unchecked videos 84% of the time.
- If all repairs fail, the app says so and offers a simpler version. It never presents a broken video as finished.

### Is the same prompt stable?
**Not perfectly, and no AI app can promise that.** llama.cpp itself doesn't guarantee identical output every time. We control it this way:
- Every finished video saves its code, settings, seed and versions, so it can be re-rendered later without the AI.
- Every test prompt runs 3 times, and we publish the consistency score.
- "Try again" makes a new version and keeps the old one.

## 3. App flow and design

**First run:** install → short PC check → choose Fast, Balanced or Best (one is recommended) → model downloads while example animations play → ready.

**Each animation:** prompt → storyboard cards → draft → final → edit or export.

| Screen area | Contents |
|---|---|
| Left | Projects |
| Centre | Chat and storyboard cards |
| Right | Video player, versions, simple controls |

**Smooth experience rules**
- Show the current step and elapsed time. No fake progress bars.
- Cancel at any time. Work continues when minimised, with a notification at the end.
- Changing text, colour, speed or shape re-renders without the AI.
- Downloads resume after interruption.
- Plain-language errors, with technical details behind a "Details" button.
- Light and dark themes, keyboard and screen-reader support.

**Size and quality choices**

| Setting | Options |
|---|---|
| Shape | 16:9 YouTube, 9:16 Shorts and TikTok, 1:1 square, 4:5 feed |
| Quality | Draft 480p, 720p, 1080p, 1440p, 4K |
| Frame rate | 30 or 60 |
| Length | About 10, 30 or 60 seconds, made from short scenes |

The kit rearranges the layout for each shape instead of cropping it.

## 4. Models and powerful PCs

| PC | Starting model | Download | Manim evidence |
|---|---|---|---|
| 8 GB memory | Qwen3.5-4B | 2.7 GB | 31% first try, 82% with a repair loop |
| 16 GB memory | JanusCoder-8B | 5.0 GB | 71% first try |
| 24 GB graphics card | Qwen3-Coder-30B | 18.6 GB | 66% first try, 89% with repairs |
| 24 GB graphics card, newest | Qwen4-35B-A3B | 36 GB | No Manim test found. About 158 tokens a second on an RTX 4090 |
| 12 GB graphics card | Gemma 4 12B | 7.1 GB | No Manim test found |

Models without evidence are labelled "Experimental" until they pass our tests.

**What a strong PC gets:** a larger model, several attempts with the best one kept, an optional visual reviewer, longer projects, 4K at 60 fps, and faster video saving on NVIDIA, AMD and Intel graphics.

**Limit to know:** the graphics card mainly speeds up the AI. Manim's standard drawing runs on the processor, so more processor cores help rendering.

## 5. Upgrades hidden from the user

| Part | How it upgrades |
|---|---|
| Models | A list in the GitHub repo. The app shows "Better model available", with size and benefit |
| AI engine and Manim | Tested together as one "engine pack". If a new pack fails its self-test, the app returns to the old one |
| App | Signed automatic updates from GitHub Releases |
| Custom models | Advanced screen: paste a Hugging Face link, then the app runs a short quality test |
| Other AI services | Advanced screen: Ollama, LM Studio or OpenRouter. OpenCode can be added later as a plug-in |

Models, renderer and prompt method each sit behind a fixed interface, so one can be replaced without rewriting the others. Old projects remember their engine version.

## 6. Tech stack

| Part | Choice | Why |
|---|---|---|
| App shell | Tauri 2 (Rust) | Small, built-in updater, proven by Jan with the same AI engine |
| Interface | React, TypeScript, Vite, Tailwind | Well known, so easier for contributors |
| Local data | SQLite | No server needed |
| AI engine | llama.cpp, Vulkan by default, optional CUDA pack | Works across graphics brands. CUDA is a large extra download |
| Animation | Manim Community 0.22.1 with private Python 3.13 | Stable release. Move to 0.30 after its final release, for its better scene checking |
| Formulas | Typst, with MiTeX for LaTeX input | No LaTeX install |
| Safety | Windows AppContainer and job limits | No network or personal files. Manim states that its own checking is not a sandbox |
| Docs site | Starlight on GitHub Pages | Free |
| Tests | Vitest, Playwright, pytest, cargo test | Covers each layer |

## 7. Project structure

Work happens in the existing repo, `BorobhaiRion/Animo`. Rename it on GitHub before launch.

```
apps/desktop/        interface (src/) and Rust core (src-tauri/)
engine/clawkit/      scene kit: layout, themes, shapes, formulas
engine/worker/       code check, dry run, layout check, render
engine/tests/        unit tests and reference images
prompts/             versioned instructions and examples
models/registry.json tested models, sizes, checksums, minimum engine
bench/               test prompts, scoring tool, published results
docs/                user, developer and research docs
.github/             tests, releases, issue and PR templates
```

The three existing studies move to `docs/research/`, with a note on what this plan replaced.

**Reuse:** [manim_skill](https://github.com/adithya-s-k/manim_skill) (MIT) for Manim rules, Jan (Apache 2.0) for engine and download patterns, and llama.cpp's own memory fitting and model switching.

## 8. Build stages

Each stage ends with a check. We don't move on until it passes.

| Stage | Build | Pass when |
|---|---|---|
| **1. Prove the engine** | Command-line version, no interface. Compare three methods: plain Manim, scene kit, plan format | At least 80% of 40 prompts acceptable, at least 80% consistent over 3 runs, typical draft under 3 minutes on your laptop |
| **2. Scene kit and safety** | Full kit, all four shapes, layout checks, sandbox | No overlap or cut-off in the reference set. Escape tests blocked |
| **3. Desktop app** | Chat, storyboard, player, projects, editing, export | Full flow works, including cancel, crash and restart |
| **4. Install and upgrade** | Installer, PC check, downloads, engine packs, updates | Works on a clean Windows PC with nothing installed |
| **5. Beta** | Documentation, licence notices, GitHub release | 5 to 10 non-coders make a video without help |
| **6. Version 1.0** | Fix beta problems, signing, public results | No known data loss, security or install blockers |

**Stage 1 details**
- 20 prompts choose the method, then 40 prompts run 3 times on the best two setups. I expect this to need several unattended hours, possibly overnight, on your laptop.
- "Acceptable" means correct, readable and matching the prompt. You and I score the videos without seeing which method made them.
- **If it fails:** try a better prompt and kit first, then another model, then an optional online model. We don't build the interface around an engine that isn't good enough.

**Not in version 1:** mobile, voiceover, Mac and Linux, custom model training, OpenCode.

## 9. Open-source release

- **Documents:** README with demo, user guide, prompt guide, model guide, architecture, build guide, contributing, code of conduct, security, privacy, changelog, third-party notices.
- **Automation:** GitHub Actions runs tests on every change and builds each release.
- **Privacy:** no tracking. The app goes online only for models, updates and services the user connects.
- **Windows warning:** without the Store, early downloads will probably show a SmartScreen warning. [SignPath Foundation](https://signpath.org/terms) signs open-source projects free, but only after a first release, so we apply during the beta. Signing reduces the warning over time rather than removing it at once.
- **Name risk:** "Manim" belongs to an existing project. The README will say Manim-Claw is unofficial, and I recommend asking the Manim Community if they are comfortable with the name before launch.

## 10. Verification

| Area | Test |
|---|---|
| Quality | Benchmark on every prompt, kit or model change. A lower score blocks the release |
| Layout | Reference images in all four shapes |
| Safety | Scenes that try to read files, use the network, start programs or run forever |
| App | Automated full run from prompt to exported video |
| Install | Clean Windows machine: install, first video, update, roll back, uninstall |
| Hardware | Your laptop (16 GB, Intel graphics), plus beta testers with 8 GB PCs and NVIDIA or AMD cards |

## 11. What approval starts

Approving starts **stage 1 only**. It downloads about 8 GB to this PC, which has 69 GB free:

| Item | Source | Size |
|---|---|---|
| JanusCoder-8B (Q4_K_M) | Hugging Face, unsloth | 5.0 GB |
| Qwen3.5-4B (Q4_K_M) | Hugging Face, unsloth | 2.7 GB |
| llama.cpp, Vulkan build | GitHub, ggml-org | 31 MB |
| Private Python 3.13 | GitHub, astral-sh | 22 MB |
| Manim 0.22.1, Typst and dependencies | PyPI | about 135 MB |

Models and tools go in a git-ignored folder. Rust is needed from stage 3, and I will ask before installing it. Nothing is pushed or published to GitHub without your go-ahead.
