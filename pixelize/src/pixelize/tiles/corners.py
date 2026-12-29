from collections.abc import Callable

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from pixelize.tiles.art import CLEAR, mirrored, side_by_side, turned, upside_down
from pixelize.tiles.painted import as_painted
from pixelize.tiles.painting import SAMPLE, groups, whole_box
from pixelize.tiles.seams import cut_along_joints
from pixelize.tiles.settings import PAINTED

# Whole stones laid over each inner corner, two tiles wide and tall with the corner in the middle: floor to the
# left, floor to the right, ceiling to the left, ceiling to the right.
NAMES = ("TL", "TR", "BL", "BR")
# In pixels of a 16 pixel tile: where, from the corner's far side, an arm of stones may end in a dark gap.
FIRST, LAST = 22, 32
THORN = 6
# A pixel stays with at least this many of its nine places filled, itself included.
HELD_BY = 4


# The clear hole in the middle of a painted window, with a tile of its rim around it.
def rim_around(window: Image.Image) -> Image.Image:
    inside_out = window.copy()
    inside_out.putalpha(ImageChops.invert(window.getchannel("A")))
    middle = window.width // 2 // SAMPLE, window.height // 2 // SAMPLE
    left, top, right, bottom = next(whole_box(inside_out, group) for group in groups(inside_out, SAMPLE)
                                    if middle in group)

    return window.crop((left - PAINTED, top - PAINTED, right + PAINTED, bottom + PAINTED))


# A cut along the dark leaves thin bits of outline that stand out like thorns, and loose dots.
def without_thorns(piece: Image.Image) -> Image.Image:
    for _ in range(2):
        solid = Image.new("L", (piece.width + 2, piece.height + 2))
        solid.paste(as_painted(piece).getchannel("A").point(lambda value: 255 if value else 0), (1, 1))
        held = solid.filter(ImageFilter.RankFilter(3, 9 - HELD_BY)).crop((1, 1, piece.width + 1, piece.height + 1))
        piece = Image.composite(piece, Image.new("RGBA", piece.size, CLEAR), held)

    return piece


# Seen as the corner at the lower right of the hole: one arm goes left under it, one goes up beside it.
def corner(rim: Image.Image, cell: int, unit: int) -> Image.Image:
    piece = rim.crop((rim.width - 2 * cell, rim.height - 2 * cell, rim.width, rim.height))
    for face in (Image.Image.copy, turned):
        piece = face(mirrored(cut_along_joints(mirrored(face(piece)), FIRST * unit, LAST * unit)))

    # Where an arm ends, its outline would stand out from the wall like a thorn.
    piece.paste(CLEAR, (0, 0, cell, THORN * unit))
    piece.paste(CLEAR, (0, 0, THORN * unit, cell))

    # The dark behind the stones is the wall's to show.
    kept = as_painted(piece).copy()
    ImageDraw.floodfill(kept, (piece.width - 1, piece.height - 1), CLEAR)
    piece.paste(CLEAR, mask=ImageChops.invert(kept.getchannel("A")))

    return without_thorns(piece)


def corner_sheet(rim: Image.Image, cell: int, unit: int) -> Image.Image:
    faces: list[Callable] = [Image.Image.copy, mirrored, upside_down, lambda part: upside_down(mirrored(part))]

    return side_by_side(*(face(corner(face(rim), cell, unit)) for face in faces))
