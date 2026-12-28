from PIL import Image

from scene_checker.boxes import Box, around, joined, shared_area
from scene_checker.checks.art import Art, art_in
from scene_checker.checks.pixels import turned
from scene_checker.checks.reason import CannotCheck
from scene_checker.marks import Mark, mark_on
from scene_checker.scan import Scan

# A mason cuts stone straight; earth, rock and wood may slope.
CUT_STONE = ("slab", "stone", "brick", "tile", "laterite", "marble", "pav")
CLEAR_EDGE = 40
LONGEST_SLANT = 11
# How many pixels across a line goes for each pixel down.
SLOPES = (1, 2, 3)
TOGETHER = 6
WORDS = "The stone is cut at a slant here. Cut stone ends straight."


def is_cut_stone(material: str) -> bool:
    return any(word in material.lower() for word in CUT_STONE)


# Where light changes clearly from a pixel to the one under it, the lighter side apart from the darker.
def edges(light: Image.Image) -> tuple[set[tuple[int, int]], set[tuple[int, int]]]:
    values, width = light.tobytes(), light.width
    darker, lighter = set(), set()
    for at in range(len(values) - width):
        change = values[at + width] - values[at]
        if abs(change) >= CLEAR_EDGE:
            (lighter if change > 0 else darker).add((at % width, at // width))

    return darker, lighter


def slanted_lines(places: set[tuple[int, int]], slope: int, way: int) -> list[Box]:
    found = []
    for x, y in places:
        if (x - way, y - 1) in places or (x - way, y) in places:
            continue

        line = [(x, y)]
        while (after := (x + way * len(line), y + len(line) // slope)) in places:
            line.append(after)

        if len(line) >= LONGEST_SLANT and len(line) // slope >= 3:
            found.append(around(Box(right, down, 1, 1) for right, down in line))

    return found


def slants(light: Image.Image) -> list[Box]:
    return [box for places in edges(light) for slope in SLOPES for way in (1, -1)
            for box in slanted_lines(places, slope, way)]


def slants_in(art: Art) -> list[Box]:
    # A clear pixel turns black here, so the end of a slab against the open air is an edge too.
    solid = Image.new("RGBA", art.picture.size, "black")
    solid.alpha_composite(art.picture)
    light = solid.convert("L")
    steep = [Box(box.y, box.x, box.height, box.width) for box in slants(turned(light))]

    return joined([*slants(light), *steep], TOGETHER)


def find(scan: Scan) -> list[Mark]:
    if not scan.ground or not scan.best_shots("ground"):
        raise CannotCheck("This needs the solid blocks, their materials and a picture of only the ground.")

    stone = [block for block, material in scan.ground if is_cut_stone(material)]
    if not stone:
        raise CannotCheck("No solid block says that it is cut stone.")

    boxes = [(art.world(box), art.zone) for art in art_in(scan, "ground") for box in slants_in(art)]

    return [mark_on(box.grown(2), "slant-cut", WORDS, zone=zone) for box, zone in boxes
            if any(shared_area(box, block) for block in stone)]
