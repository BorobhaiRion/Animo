"""What the user wants to be different in a finished video.

Before, the AI wrote the whole plan again for every wish. A small model then either copies the old plan, or loses what was good about it. Now it only
says which kind of change is meant, in a short form that knows the names of everything in the video, and the program makes the change. All the rest stays as it was.
Only if somebody is not happy with the idea itself, a new video is planned, and the AI hears what was wrong with the old one.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field, replace

from clawkit_words import COLOURS, all_names, colour_in, drawing_for, find, is_known, meant

from . import cartoon, lessons, mechanism, planner, worldplan
from .planner import Storyboard, _list, _object, _text
from .process import Cancel

SETTINGS = {  # what the program can do by itself: what people read afterwards
    "slower": "slower", "faster": "faster", "longer": "longer", "shorter": "shorter", "no labels": "without names on the pictures", "labels": "with names on the pictures", "with voice": "read aloud", "no voice": "without a voice", "sounds": "with sound effects",
    "no sounds": "without sound effects", "funny": "as a funny cartoon", "serious": "as a serious explanation", "tall": "tall, 9:16", "wide": "wide, 16:9", "square": "square, 1:1",
    "style night": "in the style Night", "style paper": "in the style Paper", "style chalkboard": "in the style Chalkboard", "style blueprint": "in the style Blueprint", "style cartoon": "in the style Cartoon",
}
# Clear words need no AI. Each one has to stand for the whole video and not for one thing in it: "make the video slower", but not "make the car slower".
_VIDEO = r"(?:(?:the |this |my )?(?:whole |entire )?(?:video|animation|clip|film|movie|it|everything|all)\b)"
_CLEAR = [(re.compile(p, re.I), s) for p, s in (
    (r"\b(?:too fast|slow(?:er)?\b(?: down)?)(?!.*\bthan\b)", "slower"), (r"\b(?:too slow|faster|speed (?:it |this )?up|quicker)(?!.*\bthan\b)", "faster"), (r"\b(?:too short|longer)(?!.*\bthan\b)", "longer"), (r"\b(?:too long|shorter)(?!.*\bthan\b)", "shorter"),
    (r"\b(?:no|without|remove|hide|delete|less|fewer) (?:all |any |the )*(?:labels?|names)\b", "no labels"), (r"\b(?:add|show|with|more|put) (?:all |the |some )*(?:labels|names)\b", "labels"),
    (r"\b(?:no|without|remove|turn off|mute) (?:the |any )*(?:voice|narration|narrator|speaking)\b", "no voice"), (r"\b(?:add|with|read it|use) (?:a |the )*(?:voice|narration|narrator|aloud|out loud)\b", "with voice"),
    (r"\b(?:no|without|remove|turn off) (?:the |any )*(?:sound effects?|sounds?|noises?)\b", "no sounds"), (r"\b(?:add|with) (?:some |the )*(?:sound effects?|sounds?)\b", "sounds"),
    (r"\b(?:funn(?:y|ier)|humou?r(?:ous)?|hilarious|more fun|fun mode|as a (?:joke|cartoon)|make it fun)\b", "funny"), (r"\b(?:serious|educational|more scientific|less (?:funny|silly)|education(?:al)? mode)\b", "serious"),
    (r"\b(?:9:16|vertical|portrait|for (?:tiktok|shorts|reels))\b", "tall"), (r"\b(?:16:9|horizontal|landscape|widescreen)\b", "wide"), (r"\b(?:1:1|square (?:video|format|ratio))\b", "square"),
    (r"\b(?:white|light|bright|paper) (?:background|style|theme)\b", "style paper"), (r"\b(?:dark|black|night) (?:background|style|theme)\b", "style night"), (r"\b(?:chalkboard|blackboard)\b", "style chalkboard"), (r"\bblueprint\b", "style blueprint"),
    (r"\b(?:more colou?r(?:ful|s)?|colou?rful(?:ler)?|cartoon (?:style|background))\b(?! (?:car|ball|flower|bird|fish))", "style cartoon"),
)]
_FILL = re.compile(rf"\b(?:please|can|could|you|make|made|is|was|be|to|and|too|much|bit|little|a|the|more|way|just|but|i|want|would|like|think|with|it's|its|in|of|for|need|needs|should|very|so|also|now|again|style|theme|mode|background|version|down|up|slow|play|run|runs|goes|go|do)\b|{_VIDEO}|[^\w\s]", re.I)
_UNHAPPY = re.compile(
    r"\b(?:but )?i (?:asked|said|meant|wanted (?:to (?:know|see)|a video))\b|\bnot what i\b|\b(?:doesn'?t|does not|didn'?t|did not|never) (?:explain|answer|show (?:how|why|what)|make sense|tell)\b|\b(?:start (?:over|again)|from scratch|completely (?:different|new)|another (?:way|idea|approach)|"
    r"different (?:way|idea|approach|story|video)|totally wrong|wrong (?:topic|idea|explanation)|is(?: all)? wrong|do it again|redo|try again|explain (?:it )?(?:better|again|more|in|like|how|why)|(?:don'?t|do not|didn'?t|can'?t|cannot) understand|confusing|boring|bad|terrible|not good|better (?:video|explanation|story|animation))\b", re.I)


ACTS = ("moves", "turns", "spins", "grows", "shrinks", "glows", "shakes", "leaves", "flows", "points")


@dataclass
class Wish:
    """The changes, sorted out."""
    settings: list[str] = field(default_factory=list)
    edits: list[dict] = field(default_factory=list)
    again: bool = False  # the idea itself was not right


def clear(text: str) -> Wish | None:
    """Wishes about the whole video in clear words. None if there is more in the sentence, so the AI has to read it."""
    rest, found = text, []
    for pattern, setting in _CLEAR:
        if pattern.search(rest):
            found.append(setting)
            rest = pattern.sub(" ", rest)
    return Wish(found) if found and not _FILL.sub(" ", rest).strip() else None


def things(board: Storyboard) -> dict[str, str]:
    """Everything that can be seen, by name, and what it is drawn as."""
    seen: dict[str, str] = {}
    for step in board.steps:
        for n in step["new"]:
            seen.setdefault(n["name"].lower(), n["draw"])
        for name, wish, _ in lessons._things(step["chart"] or {}):
            if str(name).strip():
                seen.setdefault(str(name).lower(), wish)
        if (step["chart"] or {}).get("part") == "story":
            for name, draw, _ in step["chart"]["with"]["cast"]:
                seen.setdefault(name.lower(), draw)
    return dict(list(seen.items())[:14])


def _part(board: Storyboard) -> str:
    return (board.form or {}).get("part", "")


def _told(board: Storyboard) -> str:
    """The video in a few lines, the way somebody would describe it who has just seen it."""
    lines = [f"Title: {board.title}"] + [f"Step {i}: {s['say']}" for i, s in enumerate(board.steps, 1)]
    return "\n".join([*lines, "On the screen: " + ", ".join(f"{name} (drawn as {draw})" if draw and draw.lower() != name else name for name, draw in things(board).items())])


_ASK = """You help to change a finished animated video. You get what is in the video and what the user wants. Decide what the user means, and fill in the form.

"means": what the user wants, in your own words, in one short sentence.
"kind":
- "small": single things in the video should be different: a colour, a drawing, a name, a sentence, one thing more or less. Everything else stays.
- "new": the user is not happy with the explanation or the idea, says that the question was not answered, or that the main thing is missing. Then the whole video is planned again.
"settings": only for wishes about the whole video, such as "slower", "no labels" or "tall". Otherwise empty.
"edits": only for "small". Do exactly what the user says, and nothing else.
- "draw": the thing "what" looks different. "to" is the new drawing in one to four English words, with its colour if one is wanted: "blue car", "whole man standing", "green tree".
- "name": the thing "what" gets the name "to".
- "remove": the thing "what" disappears.
- "bigger" or "smaller": the thing "what" changes its size.
- "say": the sentence of the step "step" is written new. "to" is the whole new sentence.
- "shout": only in a cartoon: the character "what" says "to" in a speech bubble in the step "step".
- "title": "to" is the new title.
- "add": something new appears in the step "step". "what" is its short name, "to" is what it looks like, and "at" is its place, such as "above house", "left" or "right".
- "act": the thing "what" does something in the step "step". "does" is the action, and "to" is where it goes or whom it is done to: a thing on the screen, "left", "right", "up", "down", or empty.
- "more": a new step after the step "step". "to" says what it shows.
- "drop": the step "step" is left out.
If a thing is changed, use its name exactly as it is on the screen."""
_SHOTS = [
    ("Title: How a letter travels\nStep 1: You put the letter into the box.\nStep 2: A truck brings it to another city.\nStep 3: The postman brings it to your friend.\nOn the screen: letter (drawn as envelope), truck (drawn as red truck), friend (drawn as woman)\n\nThe user wants: make the truck yellow and call the friend Mia",
     {"means": "The truck should be yellow, and the name of the friend is Mia.", "kind": "small", "settings": [], "edits": [{"do": "draw", "what": "truck", "to": "yellow truck"}, {"do": "name", "what": "friend", "to": "Mia"}]}),
    ("Title: Why leaves fall\nStep 1: A tree stands in the sun.\nStep 2: In autumn the leaves turn yellow.\nStep 3: The wind takes them away.\nOn the screen: tree (drawn as green tree), sun, leaves (drawn as yellow leaf)\n\nThe user wants: but why does the tree let them go?? you didnt say it",
     {"means": "The video did not explain why the tree drops its leaves, and that was the question.", "kind": "new", "settings": [], "edits": []}),
    ("Title: The water cycle\nStep 1: The sun warms the sea.\nStep 2: Water rises as vapour.\nStep 3: Clouds bring rain.\nOn the screen: sun, sea (drawn as water), cloud\n\nThe user wants: its too fast, and in the second step say that the vapour is invisible. also there should be a mountain left of the sea at the end and the cloud must move away",
     {"means": "The whole video slower, a new sentence in step 2, a mountain in the last step, and the cloud moves away.", "kind": "small", "settings": ["slower"], "edits": [{"do": "say", "step": 2, "to": "Water rises as vapour, which nobody can see."}, {"do": "add", "step": 3, "what": "mountain", "to": "mountain", "at": "left of sea"}, {"do": "act", "step": 3, "what": "cloud", "does": "moves", "to": "right"}]}),
]


def _shouts(board: Storyboard) -> str:
    """In a cartoon, the user also wants to change what somebody says."""
    if _part(board) != "story":
        return ""
    return "\nIt is a cartoon. In the speech bubbles: " + "; ".join(f"step {i}: {b['who']} says \"{b['shouts']}\"" for i, b in enumerate(board.form["beats"], 1) if b["shouts"])


def _schema(board: Storyboard) -> dict:
    """The form for exactly this video. The model can only name what is there."""
    what, step = {"enum": list(things(board)) or ["-"]}, {"type": "integer", "minimum": 1, "maximum": len(board.steps)}
    edits = [_object(do={"const": "draw"}, what=what, to=_text(40, 2)), _object(do={"const": "name"}, what=what, to=_text(20, 1)), _object(do={"enum": ["remove", "bigger", "smaller"]}, what=what), _object(do={"const": "say"}, step=step, to=_text(110, 4)),
             _object(do={"const": "title"}, to=_text(50, 3)), _object(do={"const": "add"}, step=step, what=_text(18, 1), to=_text(40, 2), at=_text(30)), _object(do={"const": "act"}, step=step, what=what, does={"enum": list(cartoon.DOES if _part(board) == "story" else ACTS)}, to=_text(30)), _object(do={"const": "more"}, step=step, to=_text(110, 4)), _object(do={"const": "drop"}, step=step)]
    if _part(board) == "story":
        edits.insert(3, _object(do={"const": "shout"}, what=what, step=step, to=_text(36, 1)))
    return _object(means=_text(170, 5), kind={"enum": ["small", "new"]}, settings=_list({"enum": list(SETTINGS)}, 0, 3), edits=_list({"anyOf": edits}, 0, 5))


_AWAY = r"^\W*(?:please |can you |could you )?(?:remove|delete|drop|skip|cut|leave out|take (?:out|away)|get rid of) (?:the |that |this )?"
_NUMBER = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6}


def _plain(board: Storyboard, text: str) -> Wish | None:
    """ "Remove step 3" and "remove the sky" cannot be misunderstood, so the AI is not asked."""
    step = re.match(_AWAY + r"(?:(?:step|sentence|scene|part) (?:number )?(\d)|(\w+) (?:step|sentence|scene|part))\W*$", text, re.I)
    if step:
        number = int(step[1]) if step[1] else len(board.steps) if step[2].lower() == "last" else _NUMBER.get(step[2].lower(), 0)
        return Wish(edits=[{"do": "drop", "step": number}]) if 1 <= number <= len(board.steps) else None
    thing = re.match(_AWAY + r"(.+?)(?: please)?\W*$", text, re.I)
    name = thing and next((n for n in things(board) if thing[1].lower() in (n, f"{n}s", n.rstrip("s"))), None)
    return Wish(edits=[{"do": "remove", "what": name}]) if name else None


def understand(model, board: Storyboard, text: str, cancel: Cancel | None = None) -> Wish:
    """What the user means. Clear words are understood without the AI."""
    if wish := clear(text) or _plain(board, text):
        return wish
    start = [{"role": "system", "content": _ASK}, *(m for q, a in _SHOTS for m in ({"role": "user", "content": q}, {"role": "assistant", "content": json.dumps(a, ensure_ascii=False)}))]
    model.use(start)
    reply = model.chat([*start, {"role": "user", "content": f"{_told(board)}{_shouts(board)}\n\nThe user wants: {text}"}], temperature=0, max_tokens=420, schema=_schema(board), cancel=cancel)
    try:
        found = json.loads(reply.text)
    except json.JSONDecodeError:
        return Wish(again=True)
    settings = [s for s in dict.fromkeys(found["settings"]) if _was_said(s, text)]
    again = found["kind"] == "new" or bool(_UNHAPPY.search(text)) and not found["edits"]
    return Wish(settings, [] if again else found["edits"], again or not settings and not found["edits"])


def _was_said(setting: str, text: str) -> bool:
    """Small models like to fill in too much. A setting only counts if the user has said something of this kind."""
    word = setting.replace("style ", "").split()[-1]
    also = {"slower": "slow|fast|time|speed", "faster": "slow|fast|speed|quick", "longer": "long|short|more", "shorter": "long|short", "labels": "label|name|word|text", "voice": "voice|speak|read|aloud|narrat|talk", "sounds": "sound|noise|music|effect", "funny": "fun|humou?r|joke|laugh|silly|comic",
            "serious": "serious|educat|scien|school", "tall": "tall|vertical|tiktok|short|reel|phone|9:16|portrait", "wide": "wide|horizontal|youtube|16:9|landscape", "square": "square|1:1|instagram", "night": "dark|black|night", "paper": "white|light|bright|paper", "chalkboard": "chalk|board", "blueprint": "blue", "cartoon": "colou?r|cartoon|bright"}
    return re.search(also.get(word, word), text, re.I) is not None


# -- making the change -------------------------------------------------------------------


def _same(name: str, other: str) -> bool:
    return re.sub(r" \d+$", "", str(name).lower().strip()) == re.sub(r" \d+$", "", str(other).lower().strip())


def _in_words(text: str, old: str, new: str) -> str:
    return re.sub(rf"\b{re.escape(old)}\b", lambda m: new if m[0].islower() or new[:1].isupper() else new[:1].upper() + new[1:], text, flags=re.I)


def _everywhere(value, change):
    """The same data with ``change`` applied to every dictionary in it."""
    if isinstance(value, dict):
        return change({k: _everywhere(v, change) for k, v in value.items()})
    return [_everywhere(v, change) for v in value] if isinstance(value, (list, tuple)) else value


class Changer:
    """Makes one change after the other in a plan. ``did`` says what was really done, for the user."""

    def __init__(self, board: Storyboard):
        self.board = replace(board, steps=json.loads(json.dumps(board.steps)), form=json.loads(json.dumps(board.form)))
        self.did: list[str] = []
        self.left: list[dict] = []  # what needs the AI once more

    def make(self, edits: list[dict]) -> None:
        for e in edits:
            done = getattr(self, "_" + {"bigger": "size", "smaller": "size"}.get(e["do"], e["do"]))(e)
            if done:
                self.did.append(done)

    # A form is the source of a ready-made picture: it is changed, and the picture is made from it again.
    def _rebuild(self, form: dict) -> bool:
        board = cartoon.board(form) if form["part"] == "story" else mechanism.build(form)
        if board is None:
            return False
        self.board = replace(board, how=self.board.how)
        return True

    def _draw(self, e: dict) -> str:
        around = " ".join([self.board.title, *self.board.facts])
        wish = _whole_body(meant(e["to"].lower().strip(), around))
        old = things(self.board).get(e["what"], "")
        if colour_in(wish) and not drawing_for(" ".join(w for w in wish.split() if w not in COLOURS)) and drawing_for(old):  # "green" alone, or "make it green"
            wish = f"{colour_in(wish)} {' '.join(w for w in old.lower().split() if w not in COLOURS)}"
        if wish == old.lower():
            return ""
        if self.board.form:
            if not is_known(wish):
                self.left.append(e)
                return ""

            def other(d: dict) -> dict:
                return {**d, "draw": wish} if _same(d.get("name", ""), e["what"]) and "draw" in d else d
            if not self._rebuild(_everywhere(self.board.form, other)):
                return ""
        else:
            for step in self.board.steps:
                for n in step["new"]:
                    if _same(n["name"], e["what"]):
                        n["draw"] = wish
                for name, _, put in lessons._things(step["chart"] or {}):
                    if _same(name, e["what"]):
                        put(wish)
        return f"{e['what']}: now {_a(wish)}"

    def _name(self, e: dict) -> str:
        new = e["to"].strip()
        if _part(self.board) == "story" and (len(new.split()) > 3 or re.search(r"[,!?.]", new)):  # this is something to say, and not a name
            return self._shout({**e, "step": 1})

        def other(d: dict) -> dict:
            d = {**d, "name": new} if _same(d.get("name", ""), e["what"]) else d
            d = {k: new if k in ("who", "to") and isinstance(v, str) and _same(v, e["what"]) and "does" in d and "say" in d else v for k, v in d.items()}
            return {k: _in_words(v, e["what"], new) if k in ("say", "does_say", "intro") and isinstance(v, str) else v for k, v in d.items()}
        if self.board.form:
            return f"{e['what']} is now called {new}" if self._rebuild(_everywhere(self.board.form, other)) else ""
        for step in self.board.steps:
            for n in step["new"]:
                if _same(n["name"], e["what"]):
                    n["words"] = new
            step["say"] = _in_words(step["say"], e["what"], new)
            if step["chart"]:
                step["chart"] = _everywhere(step["chart"], lambda d: {k: new if k == "name" and _same(v, e["what"]) else [new if _same(x, e["what"]) else x for x in v] if k in ("labels", "names") else v for k, v in d.items()})
        return f"{e['what']} is now called {new}"

    def _remove(self, e: dict) -> str:
        if self.board.form:
            form = self.board.form
            if form["part"] == "story" and len(form["cast"]) > 2:
                form["cast"] = [c for c in form["cast"] if not _same(c["name"], e["what"])]
                kept = [b for b in form["beats"] if not _same(b["who"], e["what"])]
                if len(kept) >= 2 and self._rebuild({**form, "beats": [{**b, "to": "" if _same(b["to"], e["what"]) else b["to"]} for b in kept]}):
                    return f"without {e['what']}"
            elif form["part"] in ("way", "loop") and len(form["places"]) > (3 if form["part"] == "way" else 2):
                if self._rebuild({**form, "places": [p for p in form["places"] if not _same(p["name"], e["what"])]}):
                    return f"without {e['what']}"
            self.left.append(e)
            return ""
        for step in self.board.steps:
            step["new"] = [n for n in step["new"] if not _same(n["name"], e["what"])]
            step["happens"] = [h for h in step["happens"] if not _same(h["who"], e["what"]) and not _same(h["to"], e["what"])]
            for n in step["new"]:
                if re.search(rf"\b{re.escape(e['what'])}\b", n["at"], re.I):
                    n["at"] = "middle"
        kept = [s for i, s in enumerate(self.board.steps) if s["new"] or s["chart"] or s["happens"] or any(p["new"] or p["chart"] for p in self.board.steps[:i])]
        if not kept:
            self.left.append(e)
            return ""
        self.board.steps = kept
        return f"without {e['what']}"

    def _size(self, e: dict) -> str:
        step_ = 1 if e["do"] == "bigger" else -1
        if (form := self.board.form) and form["part"] == "story":
            sizes = ["small", "medium", "big"]
            for c in form["cast"]:
                if _same(c["name"], e["what"]):
                    c["size"] = sizes[min(2, max(0, sizes.index(c["size"]) + step_))]
            return f"{e['what']} {e['do']}" if self._rebuild(form) else ""
        found = False
        for n in (n for s in self.board.steps for n in s["new"] if _same(n["name"], e["what"])):
            at = planner.SIZES.index(n["size"]) + (2 if planner.SIZES.index(n["size"]) in (1, 2) and step_ > 0 else step_)
            n["size"], found = planner.SIZES[min(len(planner.SIZES) - 1, max(0, at))], True
        return f"{e['what']} {e['do']}" if found else ""

    def _say(self, e: dict) -> str:
        number, words = e["step"] - 1, " ".join(e["to"].split())
        if number >= len(self.board.steps) or self.board.steps[number]["say"] == words:
            return ""
        self.board = with_words(self.board, [words if i == number else s["say"] for i, s in enumerate(self.board.steps)])
        return f"a new sentence in step {number + 1}"

    def _shout(self, e: dict) -> str:
        form = self.board.form
        beats, words = form["beats"], " ".join(e["to"].split())
        beat = beats[min(e["step"], len(beats)) - 1]
        if not _same(beat["who"], e["what"]):  # somebody else is on in this step, so it says it where it acts
            beat = next((b for b in beats if _same(b["who"], e["what"])), beat)
        for b in beats:
            b["shouts"] = "" if b is not beat and b["shouts"].lower() == words.lower() else b["shouts"]
        beat["shouts"] = words
        return f'{e["what"]} says "{words}"' if self._rebuild(form) else ""

    def _title(self, e: dict) -> str:
        self.board.title = e["to"].strip()
        if self.board.form:
            self.board.form.update(title=self.board.title, **({"scientific_word": ""} if "scientific_word" in self.board.form else {}))
        return "a new title"

    def _add(self, e: dict) -> str:
        number = min(e["step"], len(self.board.steps)) - 1
        step = self.board.steps[number]
        wish = meant(e["to"].lower().strip(), " ".join([self.board.title, *self.board.facts]))
        if self.board.form or any(s["chart"] for s in self.board.steps[:number + 1]) or len(step["new"]) >= 4 or not is_known(wish):  # a ready-made picture has its own places
            self.left.append(e)
            return ""
        place = " ".join(e.get("at", "").lower().split())
        free = place if place else next((p for p in ("right", "left", "top right", "top left", "middle") if all(p != n["at"].lower() for s in self.board.steps for n in s["new"])), "right")
        step["new"].append({"name": e["what"].lower().strip(), "draw": wish, "at": free, "size": "medium", "words": e["what"][:1].upper() + e["what"][1:] if e["what"].lower() != wish else "", "count": 1})
        return f"{_a(e['what'].lower())} in step {number + 1}"

    def _act(self, e: dict) -> str:
        number, to = min(e["step"], len(self.board.steps)) - 1, " ".join(e["to"].lower().split())
        if (form := self.board.form) and form["part"] == "story":
            beat = form["beats"][number]
            other = next((c["name"] for c in form["cast"] if _same(c["name"], to)), "")
            who = next(c["name"] for c in form["cast"] if _same(c["name"], e["what"]))
            beat.update(who=who, does=e["does"], to=other if other != who else "", **{"with": "" if other or e["does"] not in ("becomes", "throws") else to})
            return f"{e['what']} {e['does']} in step {number + 1}" if self._rebuild(form) else ""
        if form or any(s["chart"] for s in self.board.steps[:number + 1]) or e["does"] in ("turns", "flows", "points") and not to:
            self.left.append(e)
            return ""
        step = self.board.steps[number]
        if e["does"] == "moves" and to in ("", "away", "off", "out"):
            to = "right"
        kept = [h for h in step["happens"] if not _same(h["who"], e["what"])][:2]
        step["happens"] = [*kept, {"who": e["what"], "does": e["does"], "to": to if e["does"] in ("moves", "turns", "flows", "points") else "", "with": ""}]
        return f"{e['what']} {e['does']}{' ' + to if to and e['does'] in ('moves', 'flows', 'points') else ''} in step {number + 1}"

    def _more(self, e: dict) -> str:
        self.left.append(e)
        return ""

    def _drop(self, e: dict) -> str:
        number = e["step"] - 1
        if len(self.board.steps) < 3 or number >= len(self.board.steps):
            return ""
        form = self.board.form
        if form:
            key = {"story": "beats", "world": "steps", "way": "places", "zoom": "moments", "barrier": "moments"}.get(form["part"])
            if key is None or len(form[key]) <= 2 or not self._rebuild({**form, key: [x for i, x in enumerate(form[key]) if i != number]}):
                self.left.append(e)
                return ""
            return f"without step {e['step']}"
        gone, rest = self.board.steps[number], self.board.steps[number + 1:]
        later = " ".join(f'{h["who"]} {h["to"]}' for s in rest for h in s["happens"]).lower() + " ".join(n["at"] for s in rest for n in s["new"]).lower()
        if stay := [n for n in gone["new"] if n["name"].lower() in later]:  # somebody who is still needed comes one step later
            rest[0]["new"] = [*stay, *rest[0]["new"]][:5]
        if gone["chart"] and not rest[0]["chart"] and not rest[0]["new"]:
            rest[0]["chart"] = gone["chart"]
        del self.board.steps[number]
        return f"without step {e['step']}"


def _whole_body(wish: str) -> str:
    """The drawings of a man and a woman show only the head. Whoever asks for all of them gets somebody who stands there."""
    if re.search(r"\b(whole|full|entire|complete|standing|stands?)\b", wish) and re.search(r"\b(man|woman|person|father|mother|boy|girl|child|body|human|people|dad|mom|mum)\b", wish):
        return " ".join(filter(None, [colour_in(wish) or ("orange" if re.search(r"\b(woman|mother|girl|mom|mum)\b", wish) else "blue"), "person standing"]))
    return wish


def _a(thing: str) -> str:
    return thing if re.search(r"(?<![uis])s$", thing) or " " in thing and thing.split()[0] in ("the", "a", "an") else f"{'an' if thing[:1] in 'aeiou' else 'a'} {thing}"


def with_words(board: Storyboard, says: list[str]) -> Storyboard:
    """The same video with other sentences. The form keeps them too, so they survive the next change."""
    form, left = json.loads(json.dumps(board.form)), dict(zip([s["say"] for s in board.steps], says))
    if form:
        form = _everywhere(form, lambda d: {k: left.get(v, v) if k in ("say", "intro") and isinstance(v, str) else [left.get(x, x) if isinstance(x, str) else x for x in v] if k == "says" else v for k, v in d.items()})
    return replace(board, steps=[{**s, "say": say} for s, say in zip(board.steps, says)], form=form)


def rewrite(model, board: Storyboard, wish: str, prompt: str, shape: str, seed: int = 0, cancel: Cancel | None = None) -> Storyboard | None:
    """What the program cannot do by itself: the AI writes the plan once more, in the same form as before. None if nothing came out of it."""
    if _part(board) == "story":
        start, schema, answer = cartoon.START, cartoon._schema(2, 6), {k: v for k, v in board.form.items() if k != "part"}
    elif _part(board) == "world":
        keep = {k: board.form[k] for k in ("part", "world", "host") if k in board.form}
        start, schema, answer = worldplan.start(keep["world"]), worldplan.schema(keep["world"]), {k: v for k, v in board.form.items() if k not in keep}
    elif board.form:
        start, schema, answer = mechanism.START, mechanism.only(board.form["part"]), board.form
    else:
        return planner.change(model, board, wish, prompt, shape, seed, cancel)
    model.use(start)
    reply = model.chat([*start, {"role": "user", "content": prompt}, {"role": "assistant", "content": json.dumps(answer, ensure_ascii=False)},
                        {"role": "user", "content": f"The user has seen it and wants this change: {wish}\nFill in the form again with this change. Everything else stays word for word."}], seed=seed, temperature=0.2, max_tokens=1100, schema=schema, cancel=cancel)
    try:
        form = json.loads(reply.text)
        if _part(board) == "story":
            form.setdefault("idea", "")
            return replace(cartoon.board(form), how=board.how)
        made = mechanism.build({**form, **keep} if _part(board) == "world" else form)
        return made and replace(made, how=board.how)
    except (json.JSONDecodeError, KeyError):
        return None


def set_up(how: dict, settings: list[str]) -> dict:
    """The pace and the names, which the scene knows by itself."""
    how = dict(how or {})
    for s in settings:
        if s in ("slower", "faster", "longer", "shorter"):
            how["pace"] = round(min(2.0, max(0.55, how.get("pace", 1.0) * {"slower": 1.35, "longer": 1.35, "faster": 0.75, "shorter": 0.75}[s])), 2)
        elif s in ("labels", "no labels"):
            how["labels"] = s == "labels"
    return how


_LINE = re.compile(r"^        self\.(pace|labels)\((.+)\)\n", re.M)


def how_of(code: str) -> dict:
    """The pace and the names, as the scene itself says them."""
    return {name: float(value) if name == "pace" else value == "True" for name, value in _LINE.findall(code)}


def with_how(code: str, how: dict) -> str:
    """The same scene at another pace, or without names. No AI is needed for this."""
    lines = (f"        self.pace({how['pace']})\n" if how.get("pace", 1.0) != 1.0 else "") + ("        self.labels(False)\n" if how.get("labels") is False else "")
    return re.sub(r"(    def construct\(self\)[^\n]*:\n)", lambda m: m[1] + lines, _LINE.sub("", code), count=1)


def is_unhappy(text: str) -> bool:
    return _UNHAPPY.search(text) is not None


def told(edits: list[dict]) -> list[str]:
    """What the AI has changed, in words."""
    return [{"draw": f"{e.get('what')}: now {_a(e.get('to', ''))}", "remove": f"without {e.get('what')}", "add": f"with {_a(str(e.get('what', '')).lower())}", "act": f"{e.get('what')} {e.get('does')}", "more": "one more step", "drop": f"without step {e.get('step')}"}.get(e["do"], "") for e in edits]


def for_a_new_plan(text: str) -> str:
    return f"\nThe user has seen a video about it and was not happy. They said: \"{text}\". Make another video that does exactly what they want."


_NOT = re.compile(r"\b(?:no|not|without|less|remove|don'?t|instead of|than)\s+(?:the |a |an |any |show )*(\w+)", re.I)


def asked_for(text: str) -> tuple[str, ...]:
    """The things in a wish that can be drawn. If somebody asks "but how did the dinosaurs die", there have to be dinosaurs in the next video."""
    refused = {m.lower() for m in _NOT.findall(text)}
    words = [w for w in re.findall(r"[a-z]{3,}", text.lower()) if w not in refused and w not in _NO_THING]
    found = []
    for w in words:
        single = w[:-3] + "y" if w.endswith("ies") else w[:-1] if w.endswith("s") and not w.endswith("ss") else w
        if any(n in all_names() for n in (find(single, exact=True), find(w, exact=True)) if n) and single not in COLOURS:
            found.append(single)
    return tuple(dict.fromkeys(found))[:3]


_NO_THING = frozenset("video step steps picture pictures show time way right wrong yes no down up back stop question why idea message text file web network note name label sound voice music song color story movie film animation text words word start end new good bad better boring happy sad cool hot cold can may run walk will let give get take put see look work play change turn minus plus link mark information".split())
