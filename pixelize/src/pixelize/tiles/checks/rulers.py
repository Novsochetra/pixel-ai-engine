from itertools import groupby

from PIL import Image

from pixelize.tiles.art import mirrored, one_over_other, split, turned, upside_down
from pixelize.tiles.checks.scene import Scene
from pixelize.tiles.records import Mark
from pixelize.tiles.room.wear import SIDE_CELLS, SIDE_ROW
from pixelize.tiles.settings import EARTH

SIDE = "This wall edge is straight like a ruler. Earth and rock need a rough edge."
FOOT = "This underside is straight like a ruler. Earth and rock need a rough edge."
# In pixels of a 16 pixel tile: the longest straight run a rough edge has by chance.
LONGEST_SIDE, LONGEST_FOOT = 40, 24


# The longest run of rows whose edge is at the very same place: where it begins and how long it is.
def straight_run(part: Image.Image) -> tuple[int, int]:
    alpha = part.getchannel("A")
    boxes = [alpha.crop((0, y, part.width, y + 1)).getbbox() for y in range(part.height)]
    best, start = (0, 0), 0
    for edge, run in groupby(box[0] if box else None for box in boxes):
        count = len(list(run))
        if edge is not None and count > best[1]:
            best = start, count

        start += count

    return best


def side_marks(scene: Scene) -> list[Mark]:
    found, tile = [], scene.tile
    for first, face in ((0, Image.Image.copy), (SIDE_CELLS, mirrored)):
        row = scene.wear.mat.crop((first * tile, SIDE_ROW * tile, (first + SIDE_CELLS) * tile, (SIDE_ROW + 1) * tile))
        start, count = straight_run(face(one_over_other(*split(row, tile))))
        if count >= LONGEST_SIDE * scene.unit:
            # The run goes on from cell to cell, which lie side by side in the picture: its whole cell shows it.
            left = (first + -(-start // tile) % SIDE_CELLS) * tile + (tile // 2 if first else 0)
            box = left, SIDE_ROW * tile, left + tile // 2, (SIDE_ROW + 1) * tile
            found.append(scene.mark_of("ruler", SIDE, "mat", box))

    return found


def foot_marks(scene: Scene) -> list[Mark]:
    fringe = scene.wear.fringe
    start, count = straight_run(turned(upside_down(fringe)))
    if count < LONGEST_FOOT * scene.unit:
        return []

    middle = start + count // 2
    laid = next((part for part in scene.room.laid if part.picture == "fringe" and part.source[0] == middle), None)
    if laid is None:
        return [Mark("ruler", FOOT)]

    left = laid.x - count // 2

    return [scene.mark("ruler", FOOT, (left, laid.y, left + count, laid.y + fringe.height))]


def rulers(scene: Scene) -> list[Mark]:
    return [*side_marks(scene), *foot_marks(scene)] if scene.settings.kind == EARTH else []
