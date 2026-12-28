"""Make Manim-Claw-Setup.exe with the C# compiler that every Windows has. Nothing has to be installed.

    python tools/build_installer.py [folder for the result] [--working-copy]

It packs the last commit, or with --working-copy the files as they are now.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEAVE_OUT = ("bench/", ".github/", "installer/", "engine/tests/", "docs/research/", "docs/images/", "apps/desktop/src/", "apps/desktop/public/", ".gitignore", ".gitattributes")  # people who use the app do not need them


def files(working_copy: bool) -> dict[str, bytes]:
    git = lambda *words: subprocess.run(["git", "-C", str(ROOT), *words], capture_output=True, check=True).stdout  # noqa: E731
    if working_copy:
        names = git("ls-files", "-z", "--cached", "--others", "--exclude-standard").decode("utf-8").split("\0")
        found = {n: (ROOT / n).read_bytes() for n in names if n and (ROOT / n).is_file()}
    else:
        with tempfile.TemporaryDirectory() as folder:
            packed = Path(folder) / "head.zip"
            git("archive", "--format=zip", "-o", str(packed), "HEAD")
            with zipfile.ZipFile(packed) as z:
                found = {n: z.read(n) for n in z.namelist() if not n.endswith("/")}
    return {n: b for n, b in found.items() if not n.startswith(LEAVE_OUT)}


def build(out: Path, working_copy: bool = False) -> Path:
    compiler = Path(os.environ["SystemRoot"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    version, place = json.loads((ROOT / "apps/desktop/package.json").read_text("utf-8"))["version"], ROOT / "installer"
    out.mkdir(parents=True, exist_ok=True)
    target = out / f"Manim-Claw-Setup-{version}.exe"
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        (work / "version.cs").write_text(f'[assembly: System.Reflection.AssemblyVersion("{version}")]\n[assembly: System.Reflection.AssemblyInformationalVersion("{version}")]\n', "utf-8")

        def compile_it(result: Path, *options: str) -> None:
            done = subprocess.run([str(compiler), "/nologo", "/utf8output", "/target:winexe", "/platform:anycpu", "/optimize", f"/out:{result}", f"/win32icon:{ROOT / 'apps/desktop/public/icon.ico'}",
                                   f"/win32manifest:{place / 'app.manifest'}", str(work / "version.cs"), *options], capture_output=True, encoding="utf-8", errors="replace")
            if done.returncode:
                raise SystemExit(done.stdout + done.stderr)

        compile_it(work / "Manim-Claw.exe", "/define:START", str(place / "Start.cs"))
        with zipfile.ZipFile(work / "app.zip", "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            for name, content in {**files(working_copy), "Manim-Claw.exe": (work / "Manim-Claw.exe").read_bytes()}.items():
                z.writestr(name, content)
        compile_it(target, "/r:System.IO.Compression.dll", "/r:System.IO.Compression.FileSystem.dll", "/r:Microsoft.CSharp.dll", "/r:System.Core.dll",
                   f"/resource:{work / 'app.zip'},app.zip", str(place / "Start.cs"), str(place / "Setup.cs"))
    return target


if __name__ == "__main__":
    options = [a for a in sys.argv[1:] if not a.startswith("--")]
    made = build(Path(options[0]) if options else ROOT / "installer/out", "--working-copy" in sys.argv)
    print(f"{made}  {made.stat().st_size / 1e6:.1f} MB")
