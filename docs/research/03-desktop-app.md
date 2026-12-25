# Study 3: the install-and-go desktop app

Checked on 25 December 2026. Follows [study 1](01-web-app.md) (web) and [study 2](02-on-device.md) (on-device).

## 1. Verdict

**Yes, it is achievable.** A chat app that hides Manim, llama.cpp and the model from the user can be built with free, existing tools.

The strongest evidence is [Jan](https://github.com/janhq/jan), a free chat app already in the Microsoft Store. It ships llama.cpp inside the app and downloads models from Hugging Face. Your app would add Manim and an animation-focused chat.

| What you asked for | Possible? | Notes |
|---|---|---|
| Chat window, user gets animations | Yes | Standard app work |
| No Manim or llama.cpp setup | Yes | Ship both inside the installer |
| Models fetched automatically | Yes | Public download, no Hugging Face account needed |
| Sign in with Gmail | Yes | Free, but not needed to get the models |
| Add newer models later | Yes | Needs a tested list, see section 5 |
| OpenCode working in the background | Partly | Good with cloud models, wrong fit for small local ones, see section 4 |
| Ready the moment it is installed | Partly | The model is a 5 GB download, about 13 minutes at 50 Mbps |

**Still unproven:** how good and how fast the animations are on an ordinary laptop. Everything in this study comes from documentation, not from running it.

## 2. What the user sees, and what really happens

| User sees | Behind the scenes |
|---|---|
| Runs one installer | Installs the app with Python, Manim and llama.cpp already inside |
| "Getting your animator ready" | Checks memory, picks a model, downloads it, resumes if interrupted |
| Example animations to play with | Pre-made scenes that need no model |
| Types "Show how a sine wave works" | The model writes a scene plan, not code |
| "Planning, drawing, checking" | The app builds the Manim scene, renders it, checks the layout, retries if needed |
| Video with Edit, Redo and Save buttons | Edits change the plan and re-render, without the AI where possible |

The user should never see code, a terminal, or a raw error message.

## 3. What to use, and why

| Part | Choice | Why |
|---|---|---|
| App | Tauri | Small, supports automatic updates, used by Jan |
| AI engine | llama.cpp, Vulkan version | 31 MB, works on Intel, AMD and NVIDIA graphics, fits itself to available memory, can switch models |
| First model | JanusCoder-8B, or Qwen3.5-4B on 8 GB PCs | Best tested small models I found, see study 2 |
| Animation | Manim Community 0.22.1 with its own private Python | Ready-made Windows packages exist, so nothing is compiled on the user's PC |
| Formulas | Typst, with MiTeX to convert LaTeX | Models tend to write LaTeX, and this avoids a separate LaTeX install |
| Sign-in | Firebase Authentication | Free up to 50,000 monthly users |
| Website | Cloudflare Pages | Free |

**Put everything in the installer instead of installing it in the background.** Background installs fail on slow connections, antivirus blocks and missing permissions. The parts add up to about 200 MB, so bundling is practical. Only the model downloads separately.

## 4. Should OpenCode write the animations?

**Not as the main engine. Offer it later as an optional extra.**

| | Direct llama.cpp (recommended) | OpenCode |
|---|---|---|
| Works with small local models | Yes | Poor fit: Ollama's guide says it needs a 64K context, and JanusCoder-8B supports 32K |
| Memory | About 6 to 8 GB for JanusCoder | A 64K context alone would take about 10 GB on a model this size |
| Extra download | None | 131 MB |
| Safety | The model only fills in a plan | An agent that can run commands and edit files. Its default settings allow this without asking |
| Best use | Everyday animations | Complex scenes with a strong cloud model |

OpenCode is free and MIT-licensed, and has a server mode an app can control. It also offers some free cloud models, but they are temporary, and several use your data for training. Its terms also restrict passing its services on to others, so each user would need their own account.

For weak PCs, a simple connection to the user's own OpenRouter account does the same job with less risk.

## 5. Adding newer models

| Level | How it works | For |
|---|---|---|
| **Recommended list** | A small file on your website lists tested models. New ones appear in the app as "Better model available" | Everyone |
| **Add your own** | Paste a Hugging Face link. The app runs 5 test scenes and shows a result | Advanced users |
| **Connect a service** | OpenRouter, Ollama, LM Studio or OpenCode | Advanced users |

- Only add a model to the main list after it passes your own set of test prompts. Newer doesn't always mean better at Manim.
- A brand-new type of model may need a newer llama.cpp, so the app must be able to update itself.

## 6. Gmail sign-in

- Google requires sign-in to open in the normal browser, then return to the app. A login box inside the app is not allowed.
- Ask only for name and email. That avoids Google's longer review.
- **Let people skip it.** The models are public, so sign-in isn't needed to download them. Ask after the first successful video, when there is a reason such as saving projects.

## 7. Things that could cause trouble

| Issue | Why it matters | What to do |
|---|---|---|
| **Speed** | I estimate 1 to 4 minutes per attempt on a normal laptop | Short scene plans, instant examples, optional cloud |
| **Video encoder licence** | Manim's standard video package includes x264 and x265, which are GPL | Make the app open source, or build it with Windows' own encoder. Get legal advice before selling a closed version |
| **Windows warnings** | Unsigned apps look unsafe | Publish through the Microsoft Store |
| **Store rules** | AI apps must disclose AI use and let users report bad content | Add both before release |
| **AI-written code** | Could read or damage the user's files | Use scene plans. If free-form code is added, isolate it with no network or file access |
| **Disk and memory** | About 6 GB of disk, and 16 GB memory recommended | Check before downloading and offer the smaller model |

## 8. Build plan

| Step | What gets built | Done when |
|---|---|---|
| **1. Hidden engine** | Private Python, Manim, llama.cpp and the model working together from one command | A text prompt becomes a video, with timing and quality measured on 20 prompts |
| **2. Building blocks** | 10 to 15 scene types: titles, formulas, graphs, shapes, charts, steps, comparisons | Most of the 20 prompts look good without manual fixes |
| **3. Chat app** | Chat, progress, video player, save | Someone with no coding experience makes a video unaided |
| **4. Installer** | One installer, model download, first-run checks | Works on a clean Windows PC |
| **5. Polish** | Editing, model list, updates, optional sign-in | Ready for a small group of testers |
| **6. Release** | Website and Microsoft Store | Public launch |

**Why the engine comes first:** the chat window is the easy, predictable part. Speed and quality decide whether the product works, so they should be proven before the interface is built.

**Leave out of the first version:** mobile, voiceover, OpenCode, free-form code and custom model training.

## Sources

- Similar app: [Jan](https://github.com/janhq/jan), [how it bundles llama.cpp](https://jan.ai/docs/desktop/llama-cpp)
- AI engine: [llama.cpp releases](https://github.com/ggml-org/llama.cpp/releases), [server features](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md)
- Animation: [Manim changelog](https://docs.manim.community/en/stable/changelog.html), [Typst in Manim](https://docs.manim.community/en/stable/reference/manim.mobject.text.typst_mobject.html), [MiTeX](https://github.com/mitex-rs/mitex), [private Python builds](https://github.com/astral-sh/python-build-standalone), package sizes from PyPI
- OpenCode: [project](https://github.com/anomalyco/opencode), [server](https://opencode.ai/docs/server/), [permissions](https://opencode.ai/docs/permissions/), [free models](https://opencode.ai/docs/zen/), [terms](https://opencode.ai/legal/terms-of-service), [context requirement](https://docs.ollama.com/integrations/opencode)
- Models: [JanusCoder-8B settings](https://huggingface.co/internlm/JanusCoder-8B/raw/main/config.json), [Hugging Face download limits](https://huggingface.co/docs/hub/rate-limits)
- Sign-in: [Google desktop sign-in rules](https://developers.google.com/identity/protocols/oauth2/native-app), [Google review rules](https://support.google.com/cloud/answer/13463073), [Firebase pricing](https://firebase.google.com/pricing)
- Licences and stores: [video package contents](https://github.com/pyav-org/pyav-ffmpeg), [Microsoft Store policies](https://learn.microsoft.com/en-us/windows/apps/publish/store-policies), [Python isolation on Windows](https://blogs.windows.com/windowsdeveloper/2024/03/06/sandboxing-python-with-win32-app-isolation/)
