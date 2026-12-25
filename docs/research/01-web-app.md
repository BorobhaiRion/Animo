# Text-to-Manim web app: feasibility study

Checked on 25 December 2026. Free tiers change often, so recheck limits before launch.

## Verdict

**A free version is feasible if the animation renders in the visitor's browser instead of on a server.**

- **Rendering:** browser versions of Manim now exist. They cost you nothing to run, and AI-written code never runs on a server of yours.
- **AI model:** this is the real limit. OpenRouter's free tier gives 50 requests per day for the whole app, which is roughly 16 to 25 animations. Letting users connect their own free OpenRouter account gets around this.
- **Free server rendering:** possible at small scale, but every workable option I confirmed needs a billing account or payment method, or means running your own server.

Nothing here has been run yet. Browser render speed, and how well the free models write browser-compatible Manim, are the two things to test first.

## Recommended free stack

| Part | Choice | Free limit |
|---|---|---|
| Website | Cloudflare Pages | 500 builds a month, 25 MiB per file |
| Small backend that hides the API key | Cloudflare Workers | 100,000 requests a day, 10 ms CPU each (waiting on the AI does not count) |
| AI model | GLM-5.3 through OpenRouter, with Gemma 4 31B as backup | 20 requests a minute, 50 a day |
| Rendering | Wanim, in the visitor's browser | None, it uses their device |
| Saved videos (later) | Cloudflare R2 | 10 GB, free downloads |

How it works:

1. The user describes a scene.
2. The model writes Manim code, guided by a short API reference and a few examples.
3. The browser runs it. If it fails, the error goes back to the model, up to 2 times.
4. The user watches the animation, then edits or exports it.

Step 3 matters most. In published tests, sending errors back improved results more than fine-tuning did.

## Where to render

### In the browser (recommended)

| Option | Strengths | Problems |
|---|---|---|
| [Wanim](https://github.com/Acfboy/Wanim) | MIT licence, small, runs nearly unmodified Manim code, supports LaTeX and 3D | Only 29 stars, last updated 10 Nov 2026. It is a reimplementation, so some Manim features may be missing. I found no mention of MP4 export |
| [Ohmanim](https://github.com/noiseweaver/Ohmanim) | Runs real Manim and exports MP4 in the browser | No licence found, so don't copy its code. 60 MB first download, no 3D |
| [ManimGX](https://www.npmjs.com/package/manimgx) | MIT npm package, GPU rendering | Version 0.1.1, needs WebGPU, about 26 MB first download |
| [manim-playground](https://github.com/behackl/manim-playground) | Actively developed, uses Manim's own new renderer | Prototype from December 2026, no licence detected |

Ohmanim is useful as proof that real Manim plus MP4 export works with no server.

### On a server

| Host | Free allowance | Catch |
|---|---|---|
| Hugging Face Spaces | None for this use | Docker Spaces now need PRO, $9 a month. Many older guides are out of date on this |
| [Google Cloud Run](https://cloud.google.com/run/pricing) | About 1,250 renders a month* | Billing account required, and you pay for overuse |
| [Modal](https://modal.com/pricing) | $30 credit a month, about 3,100 renders* | Payment method required. Has proper sandboxes with network blocking |
| [Oracle Always Free](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm) | 2 ARM cores, 12 GB RAM | You manage the server and its security. Idle machines can be reclaimed |
| [Render](https://render.com/docs/free) | 0.1 CPU, 512 MB RAM | Likely too small for Manim |
| [GitHub Actions](https://docs.github.com/en/site-policy/github-terms/github-terms-for-additional-products-and-features) | Free on public repos | Terms forbid using it as an app backend |

*My estimate, assuming 3 minutes and 2 GB per render, with 1 vCPU on Cloud Run and 1 core in a Modal sandbox. I found no reliable Manim render-time benchmark.

If you need full Manim support later, Modal is the best fit because it is built to run untrusted code.

## Which AI model

Share of generated scenes that rendered successfully on ManimBench (100 test prompts):

| Model | First try | With error feedback | Can you use it? |
|---|---|---|---|
| ManimCode 4B | not reported | 97% | No public weights found |
| Qwen 3 Coder 30B, fine-tuned | 68% | 94% | I did not confirm a weights release |
| Qwen 3 Coder 30B, standard | 66% | 89% | Yes, Apache 2.0, but not in OpenRouter's free list today |
| GLM-5.3 Flash | 83% | not tested | Yes, open weights |
| DeepSeek-V4 Flash | 81% | not tested | Yes, open weights |
| GPT-4.1 (closed, for comparison) | 77% | 94% | Paid |
| Qwen3.8-27B | 59% | not tested | Yes, open weights |

The rows come from two papers with different setups, so small gaps mean little. "Rendered" also doesn't mean "looked good": overlapping text and poor layout are common failures.

**Start with GLM-5.3.** It is the strongest coding model in OpenRouter's current free list, and its licence allows commercial use for an app like this. The benchmark tested its smaller sibling, GLM-5.3 Flash, not this exact model, so we need our own test.

Small Manim fine-tunes such as [Manimancer-4B](https://huggingface.co/rachitgoyell/Manimancer-4B) can run on a normal PC, but I found no independent scores for them.

### Free model access

| Provider | Status |
|---|---|
| [OpenRouter](https://openrouter.ai/docs/api-reference/limits) | Best option. 50 requests a day, or 1,000 after a one-time $10 credit purchase |
| Groq | 100 requests a day listed for gpt-oss-120b and Qwen3.8-27B. I could not confirm that this is the free plan's figure |
| Google AI Studio | Gemma 4 appears to be free. Free-tier content is used to improve Google's products |
| NVIDIA | Trial terms forbid production use |
| Cerebras | No permanent free tier: $5 trial that needs a payment method |
| Mistral | No free API use |

OpenRouter also supports [one-click sign-in](https://openrouter.ai/docs/guides/overview/auth/oauth), so each user can bring their own account and daily allowance.

## Libraries that work with Manim

Use **Manim Community 0.22.1**, not ManimGL. It has better docs, and the benchmarks above use it.

| Library | Use | Status |
|---|---|---|
| manim-voiceover 0.4.0 | Narration synced to animation | Active |
| manim-slides 5.7.1 | Interactive presentations | Active |
| manim-dsa 0.4.0 | Data structures and algorithms | Updated Aug 2025 |
| manim-chemistry 0.5.1 | Molecules | Updated Feb 2025 |
| manim-circuit 0.0.3 | Circuits | Updated Jan 2025, needs Python below 3.13 |
| Typst (`manim[typst]`) | Formulas without installing LaTeX | Built in |
| kokoro-onnx 0.6.1 | Free text-to-speech | Active, open licence |
| manim-physics, manim-ml, manim-data-structures | | Avoid: look abandoned, and two are pinned to old versions |

These are for server or desktop Manim. Assume they won't work in Wanim unless tested.

## What users could make

| Good fit | Harder | Poor fit |
|---|---|---|
| Equations and proofs, function graphs, geometry, algorithms, charts, diagrams, text explainers | 3D scenes, videos over a minute, synced narration, precise layouts | Realistic people, characters, film-like scenes |

Tell users this up front. "Describe any scene" will bring requests Manim can't do well, so "describe a concept to explain" is a safer promise.

## Main risks

1. **Daily AI limit.** One popular day uses it up. Use sign-in with the user's own account, cache repeated prompts, and offer ready-made examples.
2. **Free models disappear.** Keep the model name in settings and always have a backup.
3. **Wanim gaps.** It is young and maintained outside the Manim project. Limit the model to features we have tested.
4. **Security.** Browser rendering protects your server, but the generated code must still run in an isolated frame, away from the page that holds the user's login or key.
5. **The name.** [Animo](https://animo.video/) is already a product that turns text into Manim animations. If "Animo" is your planned name, choose another.

## Existing projects to learn from

- [generative-manim](https://github.com/marcelo-earth/generative-manim): Apache 2.0, active, closest to this idea.
- [Code2Video](https://github.com/showlab/Code2Video): MIT, uses separate planner, coder and critic steps.
- [TheoremExplainAgent](https://github.com/TIGER-AI-Lab/TheoremExplainAgent): MIT, longer videos with free narration.

Their READMEs describe no sandbox for generated code beyond Docker, so don't copy that part for a public site.

## Next step: a small test

Run 20 varied prompts through GLM-5.3 and Gemma 4, then render the results in Wanim with up to 2 fixes each.

- **14 or more work and look acceptable:** build the browser version.
- **Fewer, because of Wanim:** try real Manim in the browser, or Modal.
- **Fewer, because of the model:** improve the prompt and examples, then test other models.

These cut-offs are my suggestion. The test needs a free OpenRouter key, and will use up to 120 requests, so spread it over 3 days on the free tier.

## Main sources

- Model tests: [ManimTrainer paper](https://arxiv.org/html/2604.18364v1), [ManimCode paper](https://arxiv.org/html/2611.08294)
- Hosting: [Hugging Face Spaces](https://huggingface.co/docs/hub/spaces-overview), [Google Cloud free tier](https://docs.cloud.google.com/free/docs/free-cloud-features), [Modal billing](https://modal.com/docs/guide/billing), [Cloudflare Workers](https://developers.cloudflare.com/workers/platform/limits/), [Cloudflare Pages](https://developers.cloudflare.com/pages/platform/limits/), [Cloudflare R2](https://developers.cloudflare.com/r2/pricing/)
- Model access: [Groq](https://console.groq.com/docs/rate-limits), [Cerebras](https://inference-docs.cerebras.ai/support/rate-limits), [Google AI Studio](https://aistudio.google.com/docs/pricing), [Mistral](https://docs.mistral.ai/admin/billing-usage/usage-limits), [NVIDIA trial terms](https://assets.ngc.nvidia.com/products/api-catalog/legal/NVIDIA%20API%20Trial%20Terms%20of%20Service.pdf), [GLM-5.3 licence](https://huggingface.co/zai-org/GLM-5.3/raw/main/LICENSE)
- Manim: [install guide](https://docs.manim.community/en/stable/installation/uv.html), [changelog](https://docs.manim.community/en/stable/changelog.html), package details from PyPI
