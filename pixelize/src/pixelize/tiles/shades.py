from math import hypot

from PIL import Image

from pixelize.tiles.art import CLEAR, empty, light_of

Colour = tuple[int, int, int]
NOOK = 6.5
NOOK_SHADES = ((2.5, 130), (4.5, 80), (NOOK, 36))
# How far down the sorted colours the shade of deep ground and the tone of far walls are found.
DEEP, FAR = 0.12, 0.75


# Where an underside runs into a wall the game lays a little soft shade. It is the only half-clear part of a set.
def nook(colour: Colour, unit: int) -> Image.Image:
    cell = 16 * unit
    out = empty(cell, cell)
    for y in range(cell):
        for x in range(cell):
            far = hypot(x // unit, 15 - y // unit)
            alpha = next((alpha for reach, alpha in NOOK_SHADES if far < reach), 0)
            out.putpixel((x, y), (*colour, alpha) if alpha else CLEAR)

    return out


def colour_of(code: str) -> Colour:
    return tuple(int(code[at:at + 2], 16) for at in (1, 3, 5))


def found_shades(wall: Image.Image) -> tuple[Colour, Colour]:
    colours = sorted((pixel[:3] for pixel in wall.get_flattened_data() if pixel[3]), key=light_of)

    return colours[int(len(colours) * DEEP)], colours[int(len(colours) * FAR)]
