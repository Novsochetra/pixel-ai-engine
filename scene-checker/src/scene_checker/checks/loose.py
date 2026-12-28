from PIL import Image, ImageChops

from scene_checker.boxes import Box, joined
from scene_checker.checks.art import art_in
from scene_checker.checks.pixels import AROUND
from scene_checker.checks.reason import CannotCheck
from scene_checker.marks import Mark, mark_on
from scene_checker.scan import Scan

STANDS_OUT = 44
CALM = 20
# One bright pixel is a star or a glint. Many together are dirt.
FEWEST = 8
NEAR = 10
EDGE = 1
DIRT = "Loose single pixels lie here like dirt. They belong to no shape."
CRUMBS = "Small loose crumbs hang in the air beside the cut-out picture."


def neighbours(light: Image.Image) -> list[Image.Image]:
    return [ImageChops.offset(light, x, y) for x, y in AROUND]


def over(pictures: list[Image.Image], choose) -> Image.Image:
    chosen = pictures[0]
    for picture in pictures[1:]:
        chosen = choose(chosen, picture)

    return chosen


# White where a pixel is unlike all eight round it, while those are like each other.
def lonely(light: Image.Image) -> Image.Image:
    near = neighbours(light)
    apart = over([ImageChops.difference(light, one) for one in near], ImageChops.darker)
    spread = ImageChops.subtract(over(near, ImageChops.lighter), over(near, ImageChops.darker))
    stands_out = apart.point(lambda value: 255 if value >= STANDS_OUT else 0)

    return ImageChops.darker(stands_out, spread.point(lambda value: 255 if value <= CALM else 0))


def white_places(mask: Image.Image) -> list[tuple[int, int]]:
    width = mask.width
    inner = range(EDGE, width - EDGE)

    return [(at % width, at // width) for at, value in enumerate(mask.tobytes())
            if value and at % width in inner and EDGE <= at // width < mask.height - EDGE]


def groups(places: list[tuple[int, int]], fewest: int) -> list[Box]:
    points = [Box(x, y, 1, 1) for x, y in places]

    return [box for box in joined(points, NEAR)
            if sum(box.x <= x < box.right and box.y <= y < box.bottom for x, y in places) >= fewest]


def find(scan: Scan) -> list[Mark]:
    if not scan.may_guess:
        raise CannotCheck("Rain, sparks and dust are single pixels too. This needs a picture without them.")

    marks = []
    for art in art_in(scan, "plain", "full"):
        light = art.picture.convert("RGB").convert("L")
        marks += [mark_on(art.world(box.grown(3)), "loose", DIRT, zone=art.zone)
                  for box in groups(white_places(lonely(light)), FEWEST)]

    for art in art_in(scan, "ground"):
        alpha = art.picture.getchannel("A").point(lambda value: 255 if value else 0)
        crumbs = ImageChops.darker(lonely(alpha), alpha)
        marks += [mark_on(art.world(box.grown(3)), "loose", CRUMBS, zone=art.zone, sure="high")
                  for box in groups(white_places(crumbs), 2)]

    return marks
