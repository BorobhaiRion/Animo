"""Which drawing belongs to a word. Without Manim, so the app can ask before it starts anything heavy.

The drawings are Microsoft's Fluent Emoji (MIT licence), organs and technical things from two more open collections, and some
of our own for what explanations need and nobody else shows, such as a solar panel or a transformer. Everyday words are translated to the names of the drawings.
"""

from __future__ import annotations

import json
import os
import re
from functools import cache
from pathlib import Path

FILE = Path(os.environ.get("CLAW_RUNTIME") or Path(__file__).resolve().parents[1] / ".runtime") / "assets/fluent-emoji-flat/package/icons.json"
_TONE = re.compile(r"-(light|medium-light|medium|medium-dark|dark)(-|$)")
# Everyday word to the name in the collection.
_SAME = {word: name for words, name in (
    ("car auto cars vehicle traffic", "automobile"), ("moon", "full-moon"), ("earth globe world", "globe-showing-europe-africa"), ("planet saturn", "ringed-planet"),
    ("rain raining precipitation shower", "cloud-with-rain"), ("snow snowing ice-crystal frost", "snowflake"), ("water liquid drop raindrop tear tears teardrop sweat sweat-drop", "droplet"), ("steam vapor vapour water-vapor water-vapour puff gas", "dashing-away"),
    ("sea ocean waves river lake flood tsunami", "water-wave"), ("tree trees", "deciduous-tree"), ("log timber firewood", "wood"), ("forest pine", "evergreen-tree"),
    ("plant plants sprout grow growth", "seedling"), ("grain-of-corn kernel bean", "seed"), ("leaf leaves", "leaf-fluttering-in-wind"), ("flower flowers", "blossom"), ("fruit apple", "red-apple"),
    ("milk", "glass-of-milk"), ("cheese", "cheese-wedge"), ("meat beef steak", "cut-of-meat"), ("insect caterpillar larva worm", "bug"), ("bee bees", "honeybee"),
    ("home", "house"), ("shop store market", "convenience-store"), ("office company business", "office-building"), ("city town", "cityscape"), ("road street way highway", "motorway"),
    ("plane flight aeroplane aircraft jet", "airplane"), ("bike cycle", "bicycle"), ("truck lorry delivery", "delivery-truck"), ("boat", "sailboat"),
    ("phone smartphone mobile cellphone", "mobile-phone"), ("computer pc screen monitor desktop", "desktop-computer"), ("tv", "television"),
    ("bulb lamp idea light-bulb lightbulb invention", "light-bulb"), ("plug electricity power", "electric-plug"), ("socket power-socket outlet power-outlet electrical-outlet plug-socket", "wall-socket"), ("adapter power-adapter charger-block charging-block phone-charger usb-charger charging-adapter", "charger"), ("lightning energy voltage current", "high-voltage"),
    ("storm thunder thunderstorm", "cloud-with-lightning-and-rain"), ("wind air breeze", "wind-face"), ("heat hot temperature", "thermometer"), ("cold", "cold-face"),
    ("money dollar dollars cash salary", "money-bag"), ("card credit", "credit-card"), ("wallet purse", "purse"), ("cart trolley buy shopping", "shopping-cart"),
    ("gift present", "wrapped-gift"), ("bag", "shopping-bags"), ("box parcel", "package"), ("book reading study", "open-book"), ("paper document file text", "page-facing-up"),
    ("letter mail post message", "envelope"), ("email", "e-mail"), ("clock time hour watch", "alarm-clock"), ("date day-planner schedule", "calendar"),
    ("lock security secure password safe vault", "locked"), ("sword fight", "dagger"), ("tool tools repair fix", "wrench"), ("germ virus bacteria bacterium germs microbes", "microbe"),
    ("vaccine vaccination injection", "syringe"), ("medicine drug tablet", "pill"), ("doctor nurse", "health-worker"), ("patient", "face-with-thermometer"),
    ("love", "red-heart"), ("heart human-heart", "anatomical-heart"), ("lung", "lungs"), ("blood blood-drop drop-of-blood", "drop-of-blood"), ("hand", "raised-hand"), ("finger fingertip", "index-pointing-up"), ("people users customers crowd team", "busts-in-silhouette"),
    ("user profile somebody customer", "bust-in-silhouette"), ("family parents", "people-hugging"), ("agreement deal partnership", "handshake"), ("friend", "person"), ("worker builder", "construction-worker"),
    ("king queen", "crown"), ("ball football", "soccer-ball"), ("music song", "musical-notes"), ("game gaming", "video-game"), ("dice", "game-die"), ("medal", "sports-medal"), ("chess", "chess-pawn"), ("puzzle", "puzzle-piece"), ("piano", "musical-keyboard"),
    ("flag goal finish", "chequered-flag"), ("map", "world-map"), ("bath", "bathtub"), ("clean wash", "sponge"), ("trash rubbish bin garbage waste", "wastebasket"),
    ("recycle recycling", "recycling-symbol"), ("smoke pollution", "fog"), ("oil petrol", "oil-drum"), ("grease fat oil-drop oil-droplet grease-drop drop-of-oil drop-of-grease drop-of-fat cooking-oil", "droplet"), ("chameleon gecko iguana salamander", "lizard"), ("bowl", "bowl-with-spoon"), ("fuel petrol-station", "fuel-pump"), ("solar sunlight sunshine", "sun"),
    ("sound volume noise speaker", "speaker-high-volume"), ("night", "night-with-stars"), ("day morning", "sunrise"), ("sleep sleeping rest", "sleeping-face"), ("dream", "thought-balloon"),
    ("happy smile joy", "grinning-face-with-smiling-eyes"), ("sad", "crying-face"), ("price-tag price-label sale-tag", "label"), ("lightning-bug glow-worm fireflies", "firefly"), ("thermos-flask vacuum-flask insulated-bottle", "thermos"), ("angry", "angry-face"), ("question why", "red-question-mark"), ("stop", "stop-sign"),
    ("yes correct right ok done", "check-mark-button"), ("no wrong false", "cross-mark"), ("up increase", "chart-increasing"), ("down decrease", "chart-decreasing"),
    ("chart statistics data", "bar-chart"), ("bus", "bus"), ("train", "locomotive"), ("rocket space", "rocket"), ("sick ill illness", "face-with-medical-mask"), ("muscle strong strength", "flexed-biceps"), ("body human", "person-standing"),
    ("shield protection protect defence", "shield"), ("teapot", "teapot"), ("tea cup coffee", "hot-beverage"), ("kettle", "teapot"), ("boil boiling cooking", "cooking"), ("cooker oven hob stovetop", "stove"), ("mesh sieve strainer membrane air-filter water-filter coffee-filter", "filter"), ("rooftop house-roof", "roof"),
    ("eat food meal lunch dinner", "fork-and-knife-with-plate"), ("internet web network online", "globe-with-meridians"), ("database storage archive", "file-cabinet"), ("servers computer-server data-centre data-center", "server"), ("chat talk speech conversation", "speech-balloon"),
    ("search find", "magnifying-glass-tilted-left"), ("fire flame burn", "fire"), ("volcano", "volcano"), ("desert", "desert"), ("fish", "fish"), ("exercise sport gym", "person-lifting-weights"),
    ("run running", "person-running"), ("walk walking", "person-walking"), ("photo picture", "framed-picture"), ("video film movie", "movie-camera"), ("win winner prize", "trophy"), ("warning danger", "warning"),
    ("bottle plastic-bottle glass-bottle water-bottle", "bottle"), ("can tin soda-can drink-can food-can tin-can", "canned-food"), ("machine motor engine generator gears cogwheel mechanism", "gear"),
    ("skeleton", "bone"), ("atom", "atom-symbol"), ("blood-cell red-blood-cell proton", "red-circle"), ("white-blood-cell neutron", "white-circle"), ("electron particle", "blue-circle"),
    ("yeast spore", "microbe"), ("balance scale scales weighing-scale justice", "balance-scale"), ("hourglass sand-timer", "hourglass-not-done"), ("galaxy", "milky-way"), ("asteroid meteor meteorite", "comet"),
    ("mars", "red-circle"), ("hurricane typhoon black-hole whirlpool spiral", "cyclone"), ("stone boulder pebble", "rock"), ("coal", "rock"), ("glacier", "snow-capped-mountain"),
    ("sheep lamb", "ewe"), ("dinosaur", "sauropod"), ("building", "office-building"), ("tower high-rise", "skyscraper"), ("bridge", "bridge-at-night"), ("power-plant power-station chimney", "factory"),
    ("warehouse mall supermarket", "department-store"), ("parliament court government museum courthouse", "classical-building"), ("law contract rules", "scroll"),
    ("pot saucepan pan soup", "pot-of-food"), ("bubble", "bubbles"), ("banknote bill", "dollar-banknote"), ("gold", "coin"), ("diamond jewel gem", "gem-stone"),
    ("mailbox", "closed-mailbox-with-raised-flag"), ("mailman postman mail-carrier", "delivery-truck"), ("router wifi wi-fi wifi-signal", "wireless"), ("cell-tower radio-tower phone-tower mobile-tower transmitter antenna satellite-dish radio-dish", "satellite-antenna"),
    ("note", "memo"), ("voter", "person-raising-hand"), ("vote voting ballot ballot-box election", "ballot-box-with-ballot"), ("knife", "kitchen-knife"), ("fork cutlery", "fork-and-knife"),
    ("plate dish", "fork-and-knife-with-plate"), ("orange", "tangerine"), ("cake", "birthday-cake"), ("tap faucet", "potable-water"), ("glass glass-of-water water-glass", "tumbler-glass"),
    ("screw bolt nut", "nut-and-bolt"), ("lightning-bolt lightning-flash thunderbolt yellow-bolt bright-bolt", "high-voltage"), ("sticky-web silk-web cobweb spiderweb", "spider-web"), ("nest bird-nest", "nest-with-eggs"), ("saw", "carpentry-saw"), ("hat", "top-hat"), ("cap", "billed-cap"), ("shoe shoes", "running-shoe"), ("shirt", "t-shirt"), ("trousers pants", "jeans"), ("jacket blazer", "coat"), ("spectrum", "rainbow"), ("sign", "placard"),
    ("corn maize", "ear-of-corn"), ("wheat grain rice", "sheaf-of-rice"), ("airport", "airplane-departure"), ("passport", "passport-control"), ("suitcase", "luggage"),
    ("beaker flask chemical chemicals", "test-tube"), ("lens magnifier magnifying-glass", "magnifying-glass-tilted-left"), ("net", "goal-net"), ("recycling-bin", "litter-in-bin-sign"),
    ("ruler", "straight-ruler"), ("h2o", "water-molecule"), ("co2 carbon", "carbon-dioxide"), ("o2", "oxygen"), ("h2", "hydrogen"), ("tank reservoir", "water-tank"),
    ("windmill turbine wind-farm", "wind-turbine"), ("solar-cell", "solar-panel"), ("lever", "seesaw"), ("microwave microwave-oven", "microwave"), ("slope inclined-plane", "ramp"), ("fridge freezer fridge-door", "refrigerator"), ("spade", "shovel"), ("desk", "table"),
    ("cell animal-cell human-cell body-cell cell-membrane", "animal-cell"), ("mitochondria", "mitochondrion"), ("neuron neurone neurons nerve-cell brain-cell synapse axon", "nerve"), ("kidney", "kidneys"), ("gut bowel small-intestine", "intestine"), ("large-intestine", "colon"),
    ("backbone vertebra vertebrae spinal-cord", "spine"), ("knee elbow", "joint"), ("capillary", "blood-vessel"), ("antibodies immune-cell", "antibody"), ("tumor cancer cancer-cell", "tumour"), ("inhaler", "asthma-inhaler"),
    ("head", "human-head"), ("arm", "human-arm"), ("transformers voltage-transformer electrical-transformer", "transformer"), ("eclipse", "solar-eclipse"), ("circuit-board electric-circuit electrical-circuit", "circuit"), ("chip computer-chip cpu processor semiconductor", "microchip"),
    ("cylinder-piston engine-piston", "piston"), ("pump hand-pump", "water-pump"), ("bee-hive hive", "beehive"), ("ammonite", "fossil"), ("pupa chrysalis", "cocoon"), ("mineral quartz", "crystal"), ("politician speaker-podium podium", "speech-podium"), ("ancestry family-history", "family-tree"),
    ("stocks stock-price", "stock-chart"), ("biomass biogas", "biofuel"), ("vegetable", "vegetables"), ("hair", "hair-root"),
    ("rain-cloud storm-cloud", "cloud-with-rain"), ("coil", "spring"), ("wave sound-wave light-wave radio-wave earthquake-wave microwave-wave microwave-radiation infrared-wave heat-wave shock-wave ground-wave seismic-wave vibration", "sine-wave"), ("ocean-wave sea-wave", "water-wave"), ("metal-ball heavy-ball steel-ball iron-ball bowling-ball cannonball", "metal-ball"),
    ("root plant-roots tree-roots", "roots"), ("wing airplane-wing plane-wing aircraft-wing aerofoil", "airfoil"), ("bird-wing", "wing"), ("light-ray white-light white-beam beam-of-light ray-of-light beam ray sunbeam laser laser-beam", "light-beam"), ("stem stalk shoot sapling", "seedling"), ("branch twig", "herb"), ("tectonic-plate crust rock-layer slab", "rock-slab"), ("sugar-cube glucose", "sugar"), ("solar-energy solar-power", "sun"), ("piggy-bank savings", "money-bag"),
    ("children kids kid", "child"), ("swimmer", "person-swimming"), ("skater", "ice-skate"), ("baker chef", "cook"), ("soldier", "guard"), ("loaf", "bread"), ("teeth", "tooth"), ("chick", "baby-chick"), ("honey", "honey-pot"),
    ("fisherman", "fishing-pole"), ("hacker programmer", "technologist"), ("plankton", "microbe"), ("bakery", "convenience-store"), ("trunk", "tree-trunk"), ("plastic-pellets pellets flakes granules", "plastic-chips"), ("traffic-light traffic-lights stoplight", "traffic-signal"), ("fire-truck", "fire-engine"), ("tennis-ball", "tennis"), ("bag-of-money", "money-bag"), ("bottle-of-milk milk-bottle", "glass-of-milk"),
) for word in words.split()}


@cache
def _all() -> dict[str, dict]:
    here = (json.loads(Path(__file__).with_name(name).read_text("utf-8"))["icons"] for name in ("clawkit_icons.json", "clawkit_drawings.json"))
    chosen, own = here  # from two open collections, and drawn by us
    return {**(json.loads(FILE.read_text("utf-8"))["icons"] if FILE.exists() else {}), **chosen, **own}


@cache
def _names() -> dict[str, frozenset[str]]:
    return {name: frozenset(name.split("-")) for name in _all() if not _TONE.search(name)}


def all_names() -> list[str]:
    """Every drawing, without people in other skin colours, flags and signs, which explain nothing."""
    return [n for n in _names() if not re.search(r"^flag-|button|square|arrow|o-clock|thirty|keycap|input-|-person$|-man$|-woman$|^man-|^woman-", n)]


def find(word: str, exact: bool = False) -> str | None:
    """The name of the drawing for a word. ``exact`` only accepts words that clearly mean one thing."""
    word = re.sub(r"[^a-z0-9]+", "-", str(word).lower()).strip("-")
    names = _names()
    for form in (word, re.sub(r"s$", "", word), re.sub(r"es$", "", word), re.sub(r"ies$", "y", word)):
        if _SAME.get(form) in names:
            return _SAME[form]
        if form in names:
            return form
    if exact or not word:
        return None
    parts = set(word.split("-"))
    if inside := [name for name, tokens in names.items() if parts <= tokens]:  # "polar bear" or "tennis"
        return min(inside, key=lambda n: (len(n.split("-")), n))
    return next((found for part in word.split("-") if len(part) > 2 and (found := find(part, exact=True))), None) if "-" in word else None


SIZES = {"tiny": 0.55, "small": 1.1, "medium": 2.0, "large": 3.4, "huge": 5.0}  # the longer side, before all is fitted to the screen


_SPECIAL = re.compile(r"\b(cuts?|section|cross|inside|through|with|showing|between|diagram|layers?|half|split)\b")
SHAPES = ("sphere", "orb", "blob", "lump", "pentagon", "hexagon", "octagon", "honeycomb", "hive", "string", "artery", "arteries", "vein", "vessel", "circle", "ball", "dot", "square", "box", "rectangle", "triangle", "ellipse", "oval", "pool", "line", "ring", "pipe", "tube", "hose", "wire", "cable", "rope", "stick", "wall", "arrow", "block", "cube", "sheet", "layer", "skin", "sensor", "metal", "iron", "steel", "surface", "panel")
_VAGUE = frozenset("orange light up down right wrong no yes ok done stop time day night why question picture photo text user day-planner find search run walk "
                   "power sound card box paper letter goal finish wood window cell small big large tiny huge simple new old open closed one two three".split())


# These only say how much or which part of something there is, or that it is a picture: "a slice of bread", "sun rays", "bank building".
_PARTS = frozenset("piece pieces slice slices ray rays beam beams surface group pile stack bunch heap pair lot icon picture drawing image symbol logo body tissue muscle drops character figure "
                   "mascot silhouette cartoon set collection outline graphic illustration building shop station system layer area bit bits cube cubes block blocks glass cup "
                   "arc arch band bands color colors colour colours shape shapes model".split())
_STATES = frozenset("open opened closed shut up down on off empty full".split())  # "lever down" is a lever


_INSIDE = {"volcano": "volcano-inside", "earth": "earth-inside", "planet": "earth-inside"}


def drawing_for(wish: str) -> str | None:
    """The drawing that fits a short wish such as "glowing light bulb". A longer description needs an artist."""
    said = str(wish).lower()
    if len(own := re.findall(r"[a-z0-9]+", said)) > 2 and "-".join(own) in _names():  # its own name, such as "page facing up"
        return "-".join(own)
    words = [w for w in re.findall(r"[a-z]+\d?", said) if w not in ("a", "an", "the", "with", "some")]
    if _SPECIAL.search(said) and len(words) < 8 and (inside := next((_INSIDE[w] for w in words if w in _INSIDE), None)):
        return inside
    if words[-1:] == ["head"] and words[:-1] and words[-2] in ("match", "matchstick", "pin", "screw", "shower", "bolt", "drill"):  # nobody has this head
        return None
    if words and re.fullmatch(r"arrows?", words[-1]):  # the collection only has arrows on blue signs
        return None
    while len(words) > 1 and words[-1] in _STATES:
        words = words[:-1]
    if words[-1:] == ["space"] and words[:1] and words[0] in ("empty", "free", "blank", "grey", "gray", "white", "black"):  # nothing at all, and no rocket
        return None
    if len(words) == 2 and words[1] in ("ball", "balls") and words[0] in COLOURS:  # a red ball is no football
        return None
    if not words or len(words) > 5 or _SPECIAL.search(said):
        return None
    if re.search(r"\w{2,}ing (the|a|an|up|out|down|into|on|from|its|his|her)\b", said):
        return None  # "a line splitting the mountain" is a line and not a mountain, but "glowing liquid" is a liquid
    if "of" in words[1:-1]:  # a glass of water is a glass, but a slice of bread is bread
        i = words.index("of", 1)
        return find("-".join(words), exact=True) or (_last_word(words[:i]) if words[i - 1] not in _PARTS else None) or _last_word(words[i + 1:])
    return _last_word(words)


def _last_word(words: list[str]) -> str | None:
    """The last words say what it is, the first ones only how. A solar panel is no sun, and a water tank is no water."""
    for start in range(len(words)):
        part = "-".join(words[start:])
        if start and part in _PARTS and (name := _last_word(words[:start])):
            return name
        if (start == 0 or part not in _VAGUE) and (name := find(part, exact=True)):
            return name
    return _last_word(words[:-1]) if len(words) > 1 and words[-1] in _PARTS else None


_ALSO = {"golden": "yellow", "amber": "orange", "violet": "purple", "lilac": "purple", "turquoise": "blue", "cyan": "blue", "navy": "blue", "silver": "grey", "silvery": "grey", "crimson": "red", "scarlet": "red", "beige": "brown",
         "bluish": "blue", "reddish": "red", "yellowish": "yellow", "greenish": "green", "brownish": "brown"}
# Drawings that have this colour already. Painted over, the Earth would lose its continents.
_USUAL = {"globe-showing-europe-africa": "blue green", "full-moon": "white yellow", "sun": "yellow orange", "deciduous-tree": "green brown", "evergreen-tree": "green", "seedling": "green",
          "leaf-fluttering-in-wind": "green", "droplet": "blue", "water-wave": "blue", "cloud": "white", "snowflake": "white blue", "ice": "white blue", "fire": "red orange yellow", "rock": "grey gray brown",
          "mountain": "grey gray brown", "honey-pot": "yellow orange brown", "seed": "brown", "roots": "brown white", "light-beam": "yellow", "gear": "grey gray", "metal-ball": "grey gray", "factory": "grey gray", "banana": "yellow",
          "carrot": "orange", "tangerine": "orange", "bread": "brown", "wood": "brown", "table": "brown", "coin": "yellow", "light-bulb": "yellow", "anatomical-heart": "red", "lungs": "pink", "brain": "pink", "bone": "white"}
_NATURAL = {"honeycomb": "yellow", "hive": "yellow", "lava": "red", "magma": "red", "artery": "red", "arteries": "red", "vessel": "red", "vessels": "red", "vein": "blue", "veins": "blue",
            "metal": "grey", "iron": "grey", "steel": "grey", "aluminium": "grey", "copper": "orange", "wooden": "brown", "skin": "pink", "sensor": "green"}
_FATTY = {"oil", "grease", "fat"}  # its drops are yellow, so that nobody takes them for water
COLOURS = ("red", "blue", "green", "yellow", "orange", "purple", "pink", "brown", "grey", "gray", "white", "black")


def colour_in(wish: str) -> str | None:
    """The colour somebody asked for, unless the drawing has it in its name, such as red-heart. Lava is red even if nobody says so."""
    words = re.findall(r"[a-z]+", str(wish).lower())
    name = drawing_for(wish) or ""
    if words == ["orange"]:  # the fruit
        return None
    words = [_ALSO.get(w, w) for w in words]
    return next((w for w in words if w in COLOURS and w not in name and w not in _USUAL.get(name, "")), None) or next((_NATURAL[w] for w in words if w in _NATURAL), None) or ("yellow" if name == "droplet" and _FATTY & set(words) else None)


def is_shape(wish: str) -> bool:
    """ "red circle" is a shape and needs no drawing, and so is "red arrow pointing up"."""
    words = [w for w in re.findall(r"[a-z]+", str(wish).lower()) if w not in ("pointing", "to", "the", "up", "down", "left", "right", "upwards", "downwards")]
    return len(words) <= 3 and any(re.sub(r"s$", "", w) in SHAPES for w in words)


# Words with two meanings. If one of the words after it is said nearby, the second drawing is meant.
_SENSES = {
    "bed": ("garden vegetable vegetables flower flowers plants raised soil seeds", "seedling"), "pot": ("plant plants soil flower flowers roots houseplant houseplants", "potted-plant"),
    "plate": ("earth rock continents tectonic earthquake earthquakes ocean crust", "rock-slab"), "can": ("watering plants plant garden", "droplet"), "mouse": ("computer click screen cursor keyboard", "computer-mouse"),
    "bat": ("ball baseball cricket hit player", "cricket-game"), "crane": ("build building construction lift site heavy", "building-construction"), "nail": ("hammer wood wall carpenter", "hammer"),
    "bark": ("tree trees trunk wood", "wood"), "trunk": ("tree trees branches leaves wood", "wood"), "match": ("fire flame light burn candle", "fire"), "star": ("film movie famous actor singer", "performing-arts"),
    "ring": ("phone call bell doorbell", "bell"), "bank": ("river water shore flood", "water-wave"), "cell": ("body blood skin plant living tissue nucleus", "microbe"), "cells": ("body blood skin plant living tissue nucleus", "microbe"),
    "plant": ("factory workers power electricity nuclear", "factory"), "seal": ("letter envelope stamp wax", "envelope"), "fly": ("fishing hook", "fishing-pole"), "current": ("electric wire battery circuit", "high-voltage"),
    "mole": ("skin body doctor", "health-worker"), "tank": ("fish aquarium", "tropical-fish"), "gym": ("school class sports hall building garden", "school"), "notes": ("music song piano sing melody", "musical-notes"),
    "bug": ("computer software program code", "laptop"), "virus": ("computer software password email", "laptop"), "shell": ("earth crust core mantle", "globe-showing-europe-africa"), "waves": ("sound ear music voice", "speaker-high-volume"),
}


def meant(wish: str, around: str) -> str:
    """What to draw for a wish, if a word in it has two meanings and the words around it tell which one: a garden bed is not for sleeping."""
    words = re.findall(r"[a-z]+", str(wish).lower())
    last = words[-1] if words else ""
    if len(words) > 3 or last not in _SENSES or len(words) > 1 and find("-".join(words), exact=True):  # "computer mouse" says it already
        return wish
    near, drawing = _SENSES[last]
    said = set(re.findall(r"[a-z]+", around.lower()))
    return drawing.replace("-", " ") if said & set(near.split()) and drawing in _names() else wish


_SCENERY = {"water": "water sea ocean lake river liquid lava magma", "ground": "ground soil earth-ground land field grass meadow", "sky": "sky", "road": "road street runway track lane"}


def scenery_for(wish: str) -> str | None:
    """Water to float on, ground to stand on: wide strips that things can be on or in. "glass of water" is something else."""
    words = [w for w in re.findall(r"[a-z]+", str(wish).lower()) if w not in ("a", "an", "the", "of", "with", "some", "deep", "calm", "surface", "wide", "pool", *COLOURS)]
    return next((kind for kind, names in _SCENERY.items() if len(words) == 1 and words[0] in names.split()), None)


def is_known(wish: str) -> bool:
    return drawing_for(wish) is not None or is_shape(wish) or scenery_for(wish) is not None
