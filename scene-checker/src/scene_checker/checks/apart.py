import re
from collections import Counter

from scene_checker.boxes import shared_area
from scene_checker.checks.reason import CannotCheck, PartlyChecked
from scene_checker.checks.support import REACH, blocks, line_boxes
from scene_checker.marks import Mark, mark_on
from scene_checker.scan import Scan, Thing

# What a thing must grow from or hold on to, by the words in its name.
HOLDS = {
    "root": ("tree", "trunk", "banyan"),
    "branch": ("tree", "trunk", "banyan"),
    "flame": ("torch", "lamp", "fire", "candle", "brazier", "pot"),
    "smoke": ("fire", "chimney", "torch", "camp"),
}
# A wall or a ledge may stand between a root and its tree.
NEAR = 48
# Short roots poke out of any bank of earth.
SHORT = 48
# A word on many things is the name of a place, not of a thing.
MOST_OF_ONE_NAME = 5
GROUND = "ground"
APART = "The {name} does not touch the {wanted} it belongs to."
UNTOLD = "{count} things do not say what they hold on to. Roots, branches, flames and smoke were judged by name."
WORDS = "The {name} is too far from any {wanted}. It belongs to nothing."


def named_words(thing: Thing) -> set[str]:
    words = re.findall(r"[a-z]+", f"{thing.name} {thing.id}".lower())

    return {word.removesuffix("s") for word in words}


# "kiln-smoke" belongs to "kiln", whatever a kiln is.
def names_of_own(scan: Scan) -> dict[str, set[str]]:
    words = {thing.id: named_words(thing) for thing in scan.things}
    often = Counter(word for own in words.values() for word in own)

    return {name: {word for word in own if often[word] <= MOST_OF_ONE_NAME} for name, own in words.items()}


def let_go(scan: Scan, thing: Thing) -> Mark | None:
    if thing.holds == GROUND:
        wanted, boxes = GROUND, [*blocks(scan), *line_boxes(scan)]
    else:
        holder = next((one for one in scan.things if one.id == thing.holds), None)
        wanted, boxes = (holder.name, [holder.box]) if holder else ("thing", [])

    if any(shared_area(thing.box.grown(REACH), box) for box in boxes):
        return None

    return mark_on(thing.box, "apart", APART.format(name=thing.name, wanted=wanted), sure="high", thing=thing.id)


def find(scan: Scan) -> list[Mark]:
    if scan.things is None:
        raise CannotCheck("This needs the list of things.")

    told = [thing for thing in scan.things if thing.holds]
    marks = [*filter(None, (let_go(scan, thing) for thing in told)), *by_name(scan)]
    untold = len(scan.things) - len(told)
    if untold:
        raise PartlyChecked(UNTOLD.format(count=untold), marks)

    return marks


# The game does not say what these hold on to, so their names must tell.
def by_name(scan: Scan) -> list[Mark]:
    marks, own_names = [], names_of_own(scan)
    for thing in [thing for thing in scan.things if not thing.holds and thing.box.height >= SHORT]:
        for part in named_words(thing) & HOLDS.keys():
            wanted = set(HOLDS[part])
            if wanted & named_words(thing) or thing.layer == "far":
                continue

            wanted |= own_names[thing.id] - HOLDS.keys()
            held = any(wanted & named_words(one) and shared_area(thing.box.grown(NEAR), one.box)
                       for one in scan.things if one.id != thing.id)
            if not held:
                words = WORDS.format(name=thing.name, wanted=HOLDS[part][0])
                marks.append(mark_on(thing.box, "apart", words, thing=thing.id))

    return marks
