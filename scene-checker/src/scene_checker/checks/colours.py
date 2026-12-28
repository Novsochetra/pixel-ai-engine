from PIL import Image

from scene_checker.boxes import Box, cell_boxes
from scene_checker.checks.art import art_in
from scene_checker.checks.pixels import cells, part
from scene_checker.checks.reason import CannotCheck
from scene_checker.marks import Mark, mark_on
from scene_checker.scan import Scan

SIDE = 64
# Shade and wet edges make many near shades of one colour, so near ones count as one. The busiest
# place of a good scene of ten zones had 51 left.
SHADES = 16
MOST_COLOURS = 96
WORDS = "Too many colours in one small place. The pictures here do not share one set of colours."


def crowded(picture: Image.Image) -> list[Box]:
    rgb = picture.convert("RGB").point(lambda value: value // SHADES * SHADES)

    return cell_boxes([(column, row) for column, row, box in cells(rgb.size, SIDE)
                       if part(rgb, box).getcolors(MOST_COLOURS) is None], SIDE)


def find(scan: Scan) -> list[Mark]:
    if not scan.best_shots("ground"):
        raise CannotCheck("Light and far layers add colours of their own. This needs a picture of only the ground.")

    return [mark_on(art.world(box), "colours", WORDS, zone=art.zone)
            for art in art_in(scan, "ground") for box in crowded(art.picture)]
