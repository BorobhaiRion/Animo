# What Manim-Claw uses

Exact versions and checksums are in `engine/engine.lock.json`, `models/registry.json` and `models/voice.json`.

| Part | Used for | Licence |
|---|---|---|
| [Manim Community](https://github.com/ManimCommunity/manim) | Drawing the animations | MIT |
| [llama.cpp](https://github.com/ggml-org/llama.cpp) | Running the AI model | MIT |
| [Python](https://github.com/astral-sh/python-build-standalone) | Running Manim | PSF-2.0 |
| [Typst](https://github.com/typst/typst) and [MiTeX](https://github.com/mitex-rs/mitex) | Formulas | Apache-2.0 |
| [whisper.cpp](https://github.com/ggml-org/whisper.cpp) and [Whisper Small](https://huggingface.co/ggerganov/whisper.cpp) by OpenAI | Voice input, an optional download | MIT |
| [pypdf](https://github.com/py-pdf/pypdf) | Reading the text of PDF files | BSD-3-Clause |
| [three.js](https://github.com/mrdoob/three.js) r188, unchanged, in `engine/worlds/three` | Draws the 3D models, with light and shadows. The models themselves are ours | MIT |
| [Fluent Emoji](https://github.com/microsoft/fluentui-emoji), packed by [Iconify](https://github.com/iconify/icon-sets) | Colour drawings. Copyright Microsoft Corporation | MIT |
| [Health Icons](https://github.com/resolvetosavelives/healthicons), packed by Iconify | 33 drawings of organs and medical things, with colours added by us | CC0-1.0 |
| [Flat Color Icons](https://github.com/icons8/flat-color-icons), packed by Iconify | 16 drawings of technical things. Copyright Icons8 | MIT |
| [Atkinson Hyperlegible Next](https://www.brailleinstitute.org/freefont/) | The app's own text | OFL-1.1, [text](licences/atkinson-hyperlegible-next-OFL.txt) |
| [Unbounded](https://github.com/googlefonts/unbounded) | Headlines of the app | OFL-1.1, [text](licences/unbounded-OFL.txt) |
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

## Licence text

For the parts under the MIT licence that are inside this repository: Flat Color Icons, Copyright (c) Icons8, and React, Copyright (c) Meta Platforms, Inc.
and affiliates.

> Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal
> in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
> copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:
>
> The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.
>
> THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
> FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
> LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
> THE SOFTWARE.
