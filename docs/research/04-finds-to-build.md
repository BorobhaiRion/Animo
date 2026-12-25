# Study 4: libraries, similar apps and what to build

Made on 26 December 2026, while the fourth test run was going. Licences, stars and dates of the projects come from the GitHub,
PyPI, npm and Hugging Face interfaces on that day. Features of other apps come from their own pages or from directories, so
they are claims, not tests.

## What similar products offer

| Product | What it is | Worth learning from |
|---|---|---|
| [Golpo](https://video.golpoai.com/llms.txt) | Paid web service for whiteboard explainers | A voice in 45+ languages, documents as a start, templates. A directory says that people can [check the script first](https://www.getapp.com/all-software/a/golpo-ai/) |
| [NotebookLM Video Overviews](https://www.eesel.ai/blog/notebooklm-short-video-overviews) | Google's videos from your sources | Narration, and a short format of about 60 seconds |
| [ManimCat](https://github.com/Wing900/ManimCat) | Open web app for maths visuals | Making, changing and sorting in one place. Still images too |
| [Animo](https://theresanaiforthat.com/ai/animo/) | Paid desktop app for Manim | Renders on the PC. It sends pictures of the video to an AI for feedback, for credits |
| [Matemium](https://www.producthunt.com/posts/1231110) | Free desktop studio, source available | The same architecture as our plan: TypeScript, Tauri and Python on the PC |

No product found is open source, works offline and needs no knowledge of code. That gap is ours. Every video service speaks, though.

## Built from this study

| Find | Why | Licence |
|---|---|---|
| [Fluent Emoji](https://github.com/microsoft/fluentui-emoji), flat | 1,586 colour drawings as shapes that Manim can draw. Ends the "circle with a word" look | MIT |
| [Kokoro 82M](https://huggingface.co/hexgrad/Kokoro-82M) | A natural voice that runs on the processor. 15 voices in 6 languages | Apache-2.0 |
| [eSpeak NG](https://github.com/espeak-ng/espeak-ng), [ONNX Runtime](https://github.com/microsoft/onnxruntime) | Needed by the voice | GPL-3.0, MIT |
| Four video styles | Other tools offer looks. Costs no computing, because the same scene is drawn again | own work |
| Storyboard check | People see and change the plan before minutes of computing | own work |
| Subtitle files | For YouTube and for people who cannot hear | own work |

The voice also has support from teaching research: [Mayer's principles](https://www.unh.edu/teaching-learning-resource-hub/sites/default/files/media/2023-06/itow-research-based-principles-for-designing-multimedia-instruction-mayer.pdf)
say that words and pictures should appear together, that the important part should be marked, and that content should come in
small steps. The kit already waits for each sentence, marks parts and shows one idea at a time.

## Good candidates for later, best first

| Find | What for | Licence | Note |
|---|---|---|---|
| [Microsoft Execution Containers](https://blogs.windows.com/windows/2026/10/07/microsoft-execution-containers-policy-driven-containment-for-ai-agents/) | The missing sandbox for model-written code | reported as MIT | Compare with calling AppContainer directly |
| A small multilingual search model | Find the right example for prompts in any language. Today only Latin letters work | open | Replaces the word matching |
| [OpenCV Zoo](https://github.com/opencv/opencv_zoo) face finder | Crop a head automatically | Apache-2.0 | Small file |
| [rembg](https://github.com/danielgatis/rembg) | Cut a person or product out of a photo | MIT | The models have their own licences |
| [manim-physics](https://github.com/Matheart/manim-physics), [manim-Chemistry](https://github.com/UnMolDeQuimica/manim-Chemistry) | Pendulums, collisions, real molecules | MIT | Both updated this autumn |
| [manim-slides](https://github.com/jeertmans/manim-slides) | Export as a presentation | MIT | For teachers |
| [Bioicons](https://github.com/duerrsimon/bioicons) | Biology and lab drawings | mixed, each drawing has its own | Needs credits in the app |
| Documents as a start | "Explain this page" | own work | The 8B model can only read a few pages |

## Looked at and left out

| Project | Reason |
|---|---|
| [Supertonic](https://github.com/supertone-oss-archive/supertonic) | Faster than Kokoro in [one test](https://raw.githubusercontent.com/gauravvij/kokoro-tts-vs-supertonic-3-tts/main/results/benchmark_report.md) and has 31 languages, but the project is archived and its model has usage limits |
| [Piper](https://github.com/OHF-Voice/piper1-gpl) | Active and very fast. A good second choice for languages that Kokoro lacks |
| [OpenMoji](https://openmoji.org/faq) | Share-alike licence, and every video would need a credit |
| [Remotion](https://github.com/remotion-dev/remotion) | Not an open licence for companies |
| [Motion Canvas](https://github.com/motion-canvas/motion-canvas), [Revideo](https://github.com/midrender/revideo), [HyperFrames](https://github.com/heygen-com/hyperframes) | Good engines that draw with a browser. A second engine would double the work, and none has Manim's maths |
| [manim-voiceover](https://github.com/ManimCommunity/manim-voiceover) | Made for people who write code. The kit already knows when each sentence appears |
| [ManimML](https://github.com/helblazer811/ManimML), [manim-data-structures](https://github.com/drageelr/manim-data-structures) | No changes since 2024 |
