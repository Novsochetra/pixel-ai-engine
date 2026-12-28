from PIL import Image

from scene_checker.boxes import Box, cell_boxes
from scene_checker.checks.art import art_in
from scene_checker.checks.pixels import cells, part
from scene_checker.marks import Mark, mark_on
from scene_checker.scan import Scan

SIDE = 16
# In 256 pixels real pixel art uses few colours again and again; its busiest places had 90. A
# blurred or stretched picture gives nearly each pixel its own.
MOST_COLOURS = 140
FEWEST_CELLS = 3
ALMOST_CLEAR = 16
ALMOST_SOLID = 240
SOFT_PIXELS = 24
# Mist, rain and light make up to an eighth of a good screen soft. A blurred picture is soft all over.
SOFT_SCREEN = 0.4
BLURRED = "This part is blurred. Its pixels are not clean squares of one colour."
HALF_CLEAR = "The edge here is half see-through. Pixel art needs a hard edge."


def blurred(picture: Image.Image, least_share: float) -> list[Box]:
    rgb = picture.convert("RGB")
    places = list(cells(rgb.size, SIDE))
    soft = [(column, row) for column, row, box in places if part(rgb, box).getcolors(MOST_COLOURS) is None]
    if len(soft) < least_share * len(places):
        return []

    return [box for box in cell_boxes(soft, SIDE) if box.area >= FEWEST_CELLS * SIDE * SIDE]


def half_clear(picture: Image.Image) -> list[Box]:
    alpha = picture.getchannel("A")
    soft = [(column, row) for column, row, box in cells(alpha.size, SIDE)
            if sum(part(alpha, box).histogram()[ALMOST_CLEAR:ALMOST_SOLID]) >= SOFT_PIXELS]

    return cell_boxes(soft, SIDE)


def find(scan: Scan) -> list[Mark]:
    marks = []
    for art in art_in(scan, "ground", "plain", "full"):
        least_share = 0 if art.kind == "ground" else SOFT_SCREEN
        marks += [mark_on(art.world(box), "blur", BLURRED, zone=art.zone, sure="high")
                  for box in blurred(art.picture, least_share)]

    for art in art_in(scan, "ground"):
        marks += [mark_on(art.world(box), "blur", HALF_CLEAR, zone=art.zone)
                  for box in half_clear(art.picture)]

    return marks
