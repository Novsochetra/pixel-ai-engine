from collections.abc import Mapping

from PIL import Image

from pixelize.tiles.art import light_of, turned
from pixelize.tiles.painting import cleared
from pixelize.tiles.records import Box, Mark
from pixelize.tiles.room.pieces import CELLS

BORDER = "The painting stops here in the middle of something. Paint it again with magenta all round."
STONE = "A stone is cut straight here. A stone must stay whole, with its dark outline."
# How light a pixel at the very edge is that shows the inside of a stone, not its outline, and how many of them in
# one straight line are no chance.
INSIDE, STRAIGHT = 90, 5
FEW = 8


# The longest straight line of light pixels with nothing over them, as (length, left, top).
def longest_level(piece: Image.Image) -> tuple[int, int, int]:
    pixels, best = piece.load(), (0, 0, 0)
    for y in range(piece.height):
        run = 0
        for x in range(piece.width):
            shown, over = pixels[x, y], pixels[x, y - 1][3] if y else 0
            run = run + 1 if shown[3] and not over and light_of(shown) > INSIDE else 0
            best = max(best, (run, x - run + 1, y))

    return best


# Where a stone is cut along a straight line on one of these sides, in the piece's own pixels.
def straight_cut(piece: Image.Image, sides: str, least: int) -> Box | None:
    for side in sides:
        face = turned(piece) if side in "lr" else piece
        is_far = side in "rb"
        run, left, top = longest_level(face.transpose(Image.Transpose.FLIP_TOP_BOTTOM) if is_far else face)
        if run >= least:
            y = face.height - 1 - top if is_far else top
            box = left, y, left + run, y + 1

            return (box[1], box[0], box[3], box[2]) if side in "lr" else box

    return None


def within(box: Box, at: Box) -> Box:
    return box[0] + at[0], box[1] + at[1], box[2] + at[0], box[3] + at[1]


# What a painting shows must end inside it; only a wall fills its picture.
def painting_marks(paintings: Mapping[str, Image.Image]) -> list[Mark]:
    found = []
    for name, painting in paintings.items():
        if name == "wall":
            continue

        shown, (width, height) = cleared(painting).getchannel("A"), painting.size
        for edge in ((0, 0, width, 1), (0, height - 1, width, height), (0, 0, 1, height),
                     (width - 1, 0, width, height)):
            strip = shown.crop(edge)
            if strip.width * strip.height - strip.histogram()[0] > FEW:
                box = within(strip.getbbox(), edge)
                found.append(Mark("border", BORDER, box, "paintings", f"painting-{name}"))

    return found


# The pieces of a whole block, by the sides they were cut on; `scale` is how many picture pixels a tile pixel has.
def piece_marks(sheet: Image.Image, boxes: Mapping[str, Box], sides: Mapping[str, str], scale: int) -> list[Mark]:
    found = []
    for name, cut in sides.items():
        at = tuple(edge * scale for edge in boxes[name])
        box = straight_cut(sheet.crop(at), cut, STRAIGHT * scale)
        if box:
            found.append(Mark("cut", STONE, within(box, at), "pieces", "pieces"))

    return found


# A lower corner stands beside a run that begins anywhere, so it must end in the dark.
def corner_marks(kit: Image.Image, tile: int) -> list[Mark]:
    found = []
    for piece, side in (("bl", "r"), ("br", "l")):
        row, column, _ = CELLS[piece]
        at = column * tile, row * tile, (column + 1) * tile, (row + 1) * tile
        inner = at[2] - 1 if side == "r" else at[0]
        edge = inner, at[1], inner + 1, at[3]
        box = straight_cut(kit.crop(edge), side, STRAIGHT * tile // 16)
        if box:
            found.append(Mark("cut", STONE, within(box, edge), "tiles", "kit"))

    return found
