from dataclasses import dataclass

from PIL import Image

from pixelize.app.api import Refused
from pixelize.tiles.art import empty, mirrored, side_by_side
from pixelize.tiles.painted import as_painted
from pixelize.tiles.painting import SAMPLE, groups, whole_box

Box = tuple[int, int, int, int]
# In painted pixels: parts of one plant lie nearer than this, and dust is smaller.
NEAR, DUST = 24, 600
START = "decor-"
# Wider than any gap inside a piece, so the pieces are found again in the picture.
GAP = 16


# A decor piece laid on the room, by its number in the set's decor sheet.
@dataclass(frozen=True)
class Placed:
    number: int
    piece: int
    x: int
    y: int
    is_mirrored: bool = False


def touch(one: Box, other: Box) -> bool:
    return (one[0] - NEAR < other[2] and other[0] - NEAR < one[2]
            and one[1] - NEAR < other[3] and other[1] - NEAR < one[3])


def around(*boxes: Box) -> Box:
    lefts, tops, rights, bottoms = zip(*boxes, strict=True)

    return min(lefts), min(tops), max(rights), max(bottoms)


# Loose blades and stones belong to the piece they lie at.
def whole_boxes(boxes: list[Box]) -> list[Box]:
    found: list[Box] = []
    for box in boxes:
        near = [other for other in found if touch(box, other)]
        found = [other for other in found if other not in near] + [around(box, *near)]

    return found if len(found) == len(boxes) else whole_boxes(found)


def decor_pieces(picture: Image.Image) -> dict[str, Image.Image]:
    boxes = whole_boxes([whole_box(picture, group) for group in groups(picture, SAMPLE)])
    large = [box for box in boxes if (box[2] - box[0]) * (box[3] - box[1]) >= DUST]
    if not large:
        raise Refused("The decor painting shows nothing on its magenta ground.")

    return {f"{START}{i}": picture.crop(box) for i, box in enumerate(sorted(large, key=lambda box: box[0]), 1)}


# All decor in one row, each piece with its own height.
def decor_sheet(pieces: list[Image.Image]) -> Image.Image:
    boxes = [as_painted(piece).getbbox() for piece in pieces]
    tight = [piece.crop(box) for piece, box in zip(pieces, boxes, strict=True) if box]

    return side_by_side(*(part for piece in tight for part in (piece, empty(GAP, 1))))


# Where each piece is in that row.
def decor_boxes(sheet: Image.Image) -> list[Box]:
    alpha = sheet.getchannel("A").reduce((1, sheet.height)).point(lambda value: 255 if value else 0)
    found, x = [], 0
    while x < sheet.width:
        gap = alpha.crop((x, 0, sheet.width, 1)).getbbox()
        if gap is None:
            break

        start = end = x + gap[0]
        while end < sheet.width and alpha.crop((end, 0, min(end + GAP, sheet.width), 1)).getbbox():
            end += 1

        left, _, right, bottom = sheet.crop((start, 0, end, sheet.height)).getbbox()
        found.append((start + left, 0, start + right, bottom))
        x = end

    return found


def lay_decor(room: Image.Image, sheet: Image.Image, boxes: list[Box], placed: list[Placed]) -> Image.Image:
    over = empty(*room.size)
    for item in placed:
        if item.piece <= len(boxes):
            piece = sheet.crop(boxes[item.piece - 1])
            over.paste(piece := mirrored(piece) if item.is_mirrored else piece, (item.x, item.y), piece)

    return Image.alpha_composite(room, over)
