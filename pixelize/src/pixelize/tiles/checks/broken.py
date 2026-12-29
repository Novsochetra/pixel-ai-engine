from PIL import Image

from pixelize.tiles.art import light_of, mirrored, rows
from pixelize.tiles.checks.scene import Scene
from pixelize.tiles.records import Mark
from pixelize.tiles.room.pieces import CELLS
from pixelize.tiles.settings import EARTH

WORDS = "The ground is broken off at this step. It needs a painted, darker end."
# In pixels of a 16 pixel tile: the rows of the end it looks at. The first one is lit on every end.
FIRST, LAST = 1, 7
# How light an end's last pixels may be, against the ground they belong to.
FINISHED = 0.85


# How light the outermost pixels are, against the painted ground beside them; dark when nothing is there.
def end_light(cell: Image.Image, ground: Image.Image, unit: int) -> float:
    pixels, lights = cell.load(), []
    for y in range(FIRST * unit, LAST * unit):
        box = rows(cell, y, y + 1).getbbox()
        if box:
            lights.append(light_of(pixels[box[2] - 1, y]))

    beside = [light_of(pixel) for pixel in rows(ground, FIRST * unit, LAST * unit).get_flattened_data() if pixel[3]]

    return sum(lights) / len(lights) / (sum(beside) / len(beside)) if lights else 0


def broken(scene: Scene) -> list[Mark]:
    if scene.settings.kind != EARTH:
        return []

    found, tile, kit = [], scene.tile, scene.wear.kit
    ground = scene.wear.mat.crop((0, tile, scene.wear.mat.width, 2 * tile))
    for piece, face in (("innerTL", Image.Image.copy), ("innerTR", mirrored)):
        row, column, _ = CELLS[piece]
        cell = face(kit.crop((column * tile, row * tile, (column + 1) * tile, (row + 1) * tile)))
        if end_light(cell, ground, scene.unit) > FINISHED:
            left = column * tile + (tile // 2 if piece == "innerTR" else 0)
            box = left, row * tile, left + tile // 2, row * tile + tile // 2
            found.append(scene.mark_of("broken", WORDS, "kit", box))

    return found
