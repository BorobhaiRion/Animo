"""The last model: it looks at the finished pictures and compares them with the captions."""

from __future__ import annotations

import base64
import json
from pathlib import Path

from .llm import ROOT, LocalModel
from .process import Cancel

_SHORT = {"type": "string", "maxLength": 160}


def _schema(pictures: int) -> dict:
    one = {"type": "object", "required": ["see", "true", "fits"], "additionalProperties": False,
           "properties": {"see": _SHORT, "true": {"type": "boolean"}, "fits": {"type": "boolean"}}}
    return {"type": "object", "required": ["pictures", "answers", "problem"], "additionalProperties": False,
            "properties": {"pictures": {"type": "array", "minItems": pictures, "maxItems": pictures, "items": one},
                           "answers": {"type": "boolean"}, "problem": {"type": "string", "maxLength": 240}}}


def review(model: LocalModel, prompt: str, stills: list[tuple[Path, str]], cancel: Cancel | None = None, motions: list[str] | None = None) -> dict | None:
    """``stills`` are pictures of the video with their captions, ``motions`` say what moves in each. None if the answer is unusable."""
    content: list[dict] = [{"type": "text", "text": f"Question: {prompt}"}]
    for number, (picture, caption) in enumerate(stills, 1):
        data = base64.b64encode(picture.read_bytes()).decode()
        moves = motions[number - 1] if motions and len(motions) == len(stills) else ""
        content += [{"type": "text", "text": f'Picture {number}, caption: "{caption}"' + (f"\nMovement in the video: {moves}" if moves else "")},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{data}"}}]
    messages = [{"role": "system", "content": (ROOT / "prompts/reviewer/system.md").read_text("utf-8").strip()}, {"role": "user", "content": content}]
    reply = model.chat(messages, temperature=0, max_tokens=700, schema=_schema(len(stills)), cancel=cancel)
    try:
        found = json.loads(reply.text)
    except json.JSONDecodeError:
        return None
    good = found["answers"] and all(p["true"] and p["fits"] for p in found["pictures"])
    return {**found, "good": good, "seconds": round(reply.seconds, 1)}


def recognises(model: LocalModel, still: Path, wish: str, cancel: Cancel | None = None) -> bool:
    """Would people recognise this drawing? First the model says what it sees without knowing what it should be. If it knew, it would agree too easily."""
    data = base64.b64encode(still.read_bytes()).decode()
    content = [{"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{data}"}},
               {"type": "text", "text": "A child made this drawing. What does it show? Say it in one to five words. If it is only some shapes, say so."}]

    def ask(content, **fields) -> dict:
        schema = {"type": "object", "required": list(fields), "additionalProperties": False, "properties": fields}
        reply = model.chat([{"role": "user", "content": content}], temperature=0, max_tokens=60, schema=schema, cancel=cancel)
        try:
            return json.loads(reply.text)
        except json.JSONDecodeError:
            return {}

    seen = ask(content, shows={"type": "string", "maxLength": 60}).get("shows")
    return bool(seen) and ask(f'A drawing was meant to be: "{wish}". Somebody who did not know that says it shows: "{seen}". Is that the same kind of thing? A truck of another colour still is one.', recognised={"type": "boolean"}).get("recognised", False)


def score(verdict: dict) -> float:
    """How good a video is in the eyes of the checker, from 0 to 1."""
    marks = [verdict["answers"], *(p[k] for p in verdict["pictures"] for k in ("true", "fits"))]
    return sum(marks) / len(marks)


def worst(verdict: dict) -> int | None:
    """The first picture with a mistake, or None if all are fine."""
    return next((i for i, p in enumerate(verdict["pictures"]) if not (p["fits"] and p["true"])), None)
