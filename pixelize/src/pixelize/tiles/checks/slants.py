from PIL import Image

from pixelize.tiles.art import mirrored
from pixelize.tiles.checks.scene import Scene
from pixelize.tiles.records import Mark
from pixelize.tiles.room.pieces import CELLS
from pixelize.tiles.settings import STONE

WORDS = "A stone slab ends at a slant at this step. It must end straight."
# Where a slab ends: in its own corner, or against the foot of a wall.
ENDS = {"tl": False, "tr": True, "innerTL": True, "innerTR": False}
# In pixels of a 16 pixel tile: the rows a slab is tall, and how far its end may wander.
FIRST, SLAB, WANDER = 2, 8, 2


# How far the end moves between its rows, seen as an end on the left.
def wander(cell: Image.Image, unit: int) -> int:
    alpha = cell.getchannel("A")
    boxes = [alpha.crop((0, y, cell.width, y + 1)).getbbox() for y in range(FIRST * unit, SLAB * unit)]
    ends = [box[0] for box in boxes if box]

    return max(ends) - min(ends) if ends else 0


def slants(scene: Scene) -> list[Mark]:
    if scene.settings.kind != STONE:
        return []

    found, tile = [], scene.tile
    for piece, is_right in ENDS.items():
        row, column, _ = CELLS[piece]
        box = column * tile, row * tile, (column + 1) * tile, row * tile + SLAB * scene.unit
        cell = scene.wear.kit.crop((*box[:3], (row + 1) * tile))
        if wander(mirrored(cell) if is_right else cell, scene.unit) > WANDER * scene.unit:
            # An inner corner shows only on the side it is for.
            half = tile // 2 if piece in ("tr", "innerTR") else 0
            shown = box[0] + half, box[1], box[0] + half + tile // 2, box[3]
            found.append(scene.mark_of("slant", WORDS, "kit", shown))

    return found
