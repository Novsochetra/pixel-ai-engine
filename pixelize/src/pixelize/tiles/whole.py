from PIL import Image

from pixelize.tiles.art import light_of, mirrored, turned, upside_down
from pixelize.tiles.seams import best_line, clear_past
from pixelize.tiles.settings import PAINTED

Box = tuple[int, int, int, int]
# The sides where a piece reaches a tile further than tiles are made of it. There it ends in the dark between two
# stones, so that no stone is cut in half.
OPEN = {"top": "lrb", "underside": "lrt", "left": "rb", "right": "lb", "foot-left": "rt", "foot-right": "lt"}
# How to turn a piece so that a side becomes its right one; the same, backwards, turns it back.
FACES = {"r": (), "l": (mirrored,), "b": (turned,), "t": (upside_down, turned)}
# How much each pixel further out costs, so the cut runs straight where there is no stone to go round.
HELD = 0.3


def grown(box: Box, sides: str, by: int) -> Box:
    return (box[0] - by * ("l" in sides), box[1] - by * ("t" in sides), box[2] + by * ("r" in sides),
            box[3] + by * ("b" in sides))


def cut_right_side(piece: Image.Image) -> Image.Image:
    pixels, first = piece.load(), piece.width - PAINTED
    cost = [[(light_of(pixels[first + x, y]) if pixels[first + x, y][3] else 0) + HELD * x
             for x in range(PAINTED)] for y in range(piece.height)]

    return clear_past(piece, first, best_line(cost))


def cut_free(block: Image.Image, box: Box, sides: str) -> Image.Image:
    piece = block.crop(grown(box, sides, PAINTED))
    for side in sides:
        for face in FACES[side]:
            piece = face(piece)

        piece = cut_right_side(piece)
        for face in reversed(FACES[side]):
            piece = face(piece)

    return piece


# The part of a piece that tiles are made of.
def used_part(piece: Image.Image, sides: str, cell: int) -> Image.Image:
    return piece.crop(grown((0, 0, *piece.size), sides, -cell))
