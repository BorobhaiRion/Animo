# Security

Manim-Claw runs code that an AI wrote. It is checked first (`engine/worker/codecheck.py`), then it runs in a Windows AppContainer
(`engine/generator/sandbox.py`) without your files, the internet or other programs.

Found a way out, or another security problem? Please do not write it in a public issue. Use
[a private report](https://github.com/BorobhaiRion/Animo/security/advisories/new). If that page is not available, open an issue that
only says that you found a security problem, without details.
