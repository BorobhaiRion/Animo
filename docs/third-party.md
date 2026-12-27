# What Manim-Claw uses

Exact versions and checksums are in `engine/engine.lock.json`, `models/registry.json` and `models/voice.json`.

| Part | Used for | Licence |
|---|---|---|
| [Manim Community](https://github.com/ManimCommunity/manim) | Drawing the animations | MIT |
| [llama.cpp](https://github.com/ggml-org/llama.cpp) | Running the AI model | MIT |
| [Python](https://github.com/astral-sh/python-build-standalone) | Running Manim | PSF-2.0 |
| [Typst](https://github.com/typst/typst) and [MiTeX](https://github.com/mitex-rs/mitex) | Formulas | Apache-2.0 |
| [Fluent Emoji](https://github.com/microsoft/fluentui-emoji), packed by [Iconify](https://github.com/iconify/icon-sets) | Colour drawings. Copyright Microsoft Corporation | MIT |
| [Atkinson Hyperlegible Next](https://www.brailleinstitute.org/freefont/) | The app's own text | OFL-1.1 |
| [React](https://github.com/facebook/react) | The app window | MIT |

Downloaded inside the app, only if you want them:

| Part | Used for | Licence |
|---|---|---|
| [JanusCoder 8B](https://huggingface.co/internlm/JanusCoder-8B) | Drawing, and writing scenes in Fast | Apache-2.0 |
| [Qwen3.5 4B](https://huggingface.co/unsloth/Qwen3.5-4B-GGUF) | The main AI: reading, planning and checking | Apache-2.0 |
| [Qwen3.5 9B](https://huggingface.co/unsloth/Qwen3.5-9B-GGUF) | Planning in more detail | Apache-2.0 |
| [Gemma 4 E4B](https://huggingface.co/unsloth/gemma-4-E4B-it-GGUF) | Reading, planning and building, optional | Apache-2.0 |
| [Gemma 4 12B](https://huggingface.co/unsloth/gemma-4-12b-it-GGUF) | Reading, planning and building, optional | Apache-2.0 |
| [JanusCoder 14B](https://huggingface.co/unsloth/JanusCoder-14B-GGUF) | Drawing, optional | Apache-2.0 |
| [Gemma 4 26B](https://huggingface.co/unsloth/gemma-4-26B-A4B-it-GGUF) | Reading, planning and building, optional | Apache-2.0 |
| [Qwen3.8 27B](https://huggingface.co/unsloth/Qwen3.8-27B-GGUF) | Reading, planning and building, optional | Apache-2.0 |
| [Qwen4 35B](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF) | Reading, planning and building, optional | Apache-2.0 |
| [Kokoro 82M](https://huggingface.co/hexgrad/Kokoro-82M), converted by the [ONNX community](https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX) | The voice | Apache-2.0 |
| [ONNX Runtime](https://github.com/microsoft/onnxruntime) | Running the voice | MIT |
| [eSpeak NG](https://github.com/espeak-ng/espeak-ng) | Pronunciation | GPL-3.0 |
