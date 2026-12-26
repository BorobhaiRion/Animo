"""Render LaTeX without LaTeX.

Manim turns every formula into an SVG by calling a LaTeX install. This module
replaces that one step with Typst and the MiTeX package, both of which ship with
the app. ``MathTex``, ``Tex``, axis numbers and ``get_part_by_tex`` keep working.
"""

from __future__ import annotations

import hashlib
import math
import os
import re
from pathlib import Path
from xml.etree import ElementTree as ET

import manim
import svgelements as se
import typst
from manim import config
from manim.mobject.text import tex_mobject

from . import typst_in_lock

if typst_in_lock.refused():
    typst_in_lock.answer_for(typst._typst)

MITEX = "0.2.8"
PACKAGES = Path(
    os.environ.get("CLAW_RUNTIME") or Path(__file__).resolve().parents[2] / ".runtime"
) / "typst-packages"
SVG_NS = "http://www.w3.org/2000/svg"
_OPEN = re.compile(r"\\special\{dvisvgm:raw <g id='([^']+)'>\}")
_CLOSE = r"\special{dvisvgm:raw </g>}"
_LEAVES = {"path", "use", "rect", "line", "polygon", "polyline", "circle", "ellipse"}

# Things models write that MiTeX does not know. All are layout hints or synonyms.
_REPLACE = [
    (re.compile(r"\\(?:displaystyle|textstyle|limits|nolimits|centering|noindent)(?![A-Za-z])"), ""),
    (re.compile(r"\\begin\{(?:align|equation|gather)\*?\}"), r"\\begin{aligned}"),
    (re.compile(r"\\end\{(?:align|equation|gather)\*?\}"), r"\\end{aligned}"),
    (re.compile(r"\\(?:dfrac|tfrac|cfrac)(?![A-Za-z])"), r"\\frac"),
]

ET.register_namespace("", SVG_NS)
ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")


class FormulaError(ValueError):
    """The formula is not valid LaTeX, or uses a command that is not supported."""


def _marker_color(index: int) -> str:
    # Dark, unique and never black, so it cannot clash with real glyph colours.
    return f"{index + 1:02x}0001"


def _compile(latex: str, text_mode: bool) -> ET.Element:
    if "`" in latex:
        raise FormulaError("Backticks are not allowed in formulas.")
    function = "mitext" if text_mode else "mitex"
    source = (
        "#set page(width: auto, height: auto, margin: 0pt, fill: none)\n"
        "#set text(size: 10pt)\n"
        f'#import "@preview/mitex:{MITEX}": mitex, mitext\n'
        f"#{function}(```latex\n{latex}\n```.text)\n"
    )
    try:
        svg = typst.Compiler(
            source.encode(), package_path=str(PACKAGES), package_cache_path=str(PACKAGES)
        ).compile(format="svg")
    except Exception as error:  # typst raises its own unexported error type
        reason = str(error).strip().splitlines()
        raise FormulaError(f"Cannot render formula {latex!r}: {reason[0] if reason else error}") from error
    return ET.fromstring(svg)


def _fill_strokes(root: ET.Element) -> None:
    """Turn fraction bars, root bars and other stroked lines into filled shapes.

    Manim draws formulas with a stroke width of 0, so a stroked line would be invisible.
    """
    for leaf in root.iter():
        if not isinstance(leaf.tag, str) or leaf.tag.rsplit("}", 1)[-1] != "path":
            continue
        stroke, width = leaf.get("stroke"), float(leaf.get("stroke-width") or 0)
        if not stroke or stroke == "none" or width <= 0:
            continue
        path = se.Path(leaf.get("d"))
        outline = []
        for segment in path:
            if not isinstance(segment, (se.Line, se.Close)) or segment.start is None or segment.end is None:
                continue
            (x0, y0), (x1, y1) = segment.start, segment.end
            length = math.hypot(x1 - x0, y1 - y0)
            if length < 1e-6:
                continue
            nx, ny = -(y1 - y0) / length * width / 2, (x1 - x0) / length * width / 2
            outline.append(f"M {x0 + nx} {y0 + ny} L {x1 + nx} {y1 + ny} L {x1 - nx} {y1 - ny} L {x0 - nx} {y0 - ny} Z")
        if outline:
            leaf.set("d", " ".join(outline))
            leaf.set("fill", stroke)
            for attribute in [a for a in leaf.attrib if a.startswith("stroke")]:
                del leaf.attrib[attribute]


def _split_markers(expression: str) -> tuple[str, str, list[str]]:
    """Return (plain LaTeX, LaTeX with one colour per part, part ids)."""
    ids: list[str] = []
    plain, colored, pos = "", "", 0
    while pos < len(expression):
        if match := _OPEN.match(expression, pos):
            colored += rf"\textcolor[HTML]{{{_marker_color(len(ids))}}}{{"
            ids.append(match.group(1))
            pos = match.end()
        elif expression.startswith(_CLOSE, pos):
            colored += "}"
            pos += len(_CLOSE)
        else:
            plain += expression[pos]
            colored += expression[pos]
            pos += 1
    return plain, colored, ids


def _group_parts(root: ET.Element, ids: list[str]) -> None:
    """Move each coloured leaf into ``<g id=part>`` so Manim can find the parts."""
    colors = {"#" + _marker_color(i): name for i, name in enumerate(ids)}
    groups = {name: ET.Element(f"{{{SVG_NS}}}g", {"id": name}) for name in ids}
    parents = {child: parent for parent in root.iter() for child in parent}

    def chain(leaf: ET.Element) -> list[ET.Element]:
        nodes = [leaf]
        while nodes[-1] in parents:
            nodes.append(parents[nodes[-1]])
        return nodes

    leaves = [
        e for e in root.iter()
        if isinstance(e.tag, str) and e.tag.rsplit("}", 1)[-1] in _LEAVES
        and not any(isinstance(p.tag, str) and p.tag.rsplit("}", 1)[-1] in {"defs", "symbol", "clipPath"}
                    for p in chain(e))
    ]
    last_main = next((name for name in ids if not name.endswith(tex_mobject.MATHTEX_SUBSTRING)), None)
    owner = {}
    for name in ids:
        if name.endswith(tex_mobject.MATHTEX_SUBSTRING):
            owner[name] = last_main
        else:
            last_main = name
    placed: list[tuple[str | None, ET.Element]] = []
    for leaf in leaves:
        nodes = chain(leaf)
        transform = " ".join(
            t for node in reversed(nodes) if (t := node.get("transform")) and node is not root
        )
        paint = next((c for node in nodes for a in ("fill", "stroke")
                      if (c := (node.get(a) or "").lower()) in colors), None)
        copy = ET.Element(leaf.tag, dict(leaf.attrib))
        if transform:
            copy.set("transform", transform)
        for attribute in ("fill", "stroke"):
            if (copy.get(attribute) or "").lower() in colors:
                copy.set(attribute, "#000000")
        placed.append((colors.get(paint) if paint else None, copy))
    for child in list(root):
        if not (isinstance(child.tag, str) and child.tag.rsplit("}", 1)[-1] in {"defs", "style"}):
            root.remove(child)
    current = ids[0] if ids else None
    for name, leaf in placed:
        # Fraction bars and roots carry no colour: they belong to the part being drawn.
        name = name or current
        current = name
        groups[name].append(leaf)
    for name in ids:
        (groups[owner[name]] if name in owner else root).append(groups[name])


def latex_to_svg(expression: str, environment: str | None = None, tex_template=None) -> Path:
    """Drop-in replacement for ``manim.utils.tex_file_writing.tex_to_svg_file``."""
    expression = re.sub(r"(?<!\\)%", r"\\%", expression)  # in LaTeX a plain % would hide the rest of the line
    text_mode = environment is None or environment == "center"
    plain, colored, ids = _split_markers(expression)
    if not text_mode and ("&" in plain or r"\\" in plain) and r"\begin{" not in plain:
        plain = rf"\begin{{aligned}}{plain}\end{{aligned}}"
        colored = plain if len(ids) <= 1 else rf"\begin{{aligned}}{colored}\end{{aligned}}"
    for pattern, replacement in _REPLACE:
        plain, colored = pattern.sub(replacement, plain), pattern.sub(replacement, colored)

    key = hashlib.sha256(f"{MITEX}|5|{text_mode}|{colored}|{ids}".encode()).hexdigest()[:16]
    target = config.get_dir("tex_dir") / f"claw-{key}.svg"
    if target.exists():
        return target
    target.parent.mkdir(parents=True, exist_ok=True)

    if len(ids) <= 1:
        root = _compile(plain, text_mode)
    else:
        try:
            root = _compile(colored, text_mode)
        except FormulaError:
            # Parts that split a command in half cannot be coloured. Draw the whole formula.
            root = _compile(plain, text_mode)
    _fill_strokes(root)
    if ids:
        _group_parts(root, ids)
    ET.ElementTree(root).write(target, encoding="utf-8", xml_declaration=True)
    return target


def install() -> None:
    """Make every Manim formula use Typst. Safe to call more than once."""
    tex_mobject.tex_to_svg_file = latex_to_svg
    manim.utils.tex_file_writing.tex_to_svg_file = latex_to_svg
