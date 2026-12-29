from collections.abc import Iterator
from dataclasses import replace
from typing import NamedTuple

from pixelize.app.api import Refused
from pixelize.tiles.art import side_by_side
from pixelize.tiles.checks.cleaning import pixel_marks
from pixelize.tiles.checks.cuts import corner_marks, piece_marks
from pixelize.tiles.corners import corner_sheet, without_thorns
from pixelize.tiles.cover import cover_sheet, cover_tops, covered
from pixelize.tiles.cutting import Pictures, cut_pieces, open_sides
from pixelize.tiles.decor import START, decor_sheet
from pixelize.tiles.hanging import hanging
from pixelize.tiles.kit import Layout
from pixelize.tiles.parts import WIDE, Cutter, Parts
from pixelize.tiles.records import Mark
from pixelize.tiles.room.wear import Wear
from pixelize.tiles.settings import Settings
from pixelize.tiles.shades import colour_of, found_shades
from pixelize.tiles.sheet import SPOTS, one_sheet, pixel_sheet
from pixelize.tiles.whole import used_part

# What the game reads, and what a block painted whole gives as well: tiles without their cover, the cover, and
# whole stones to lay over the inner corners.
FILES = ("kit", "mat", "fill", "fringe")
EXTRA_FILES = ("bare-kit", "bare-mat", "cover", "corner")


# A lower corner with its stones whole, a tile further each way, to lie over the run that begins beside it.
WHOLE_FEET = ("whole-foot-left", "whole-foot-right")


def parts_of(pieces: Pictures, settings: Settings) -> Parts:
    try:
        return Cutter(settings).cut(pieces)
    except (IndexError, ValueError) as error:
        raise Refused(f"A piece is too small to cut tiles from. Paint the pieces bigger. ({error})") from None


def tiles_of(pieces: Pictures, settings: Settings) -> Pictures:
    parts = parts_of(pieces, settings)
    shade = colour_of(settings.shade) if settings.shade else found_shades(parts.fill)[0]
    layout, found = Layout(parts, settings, shade), {}
    if "cover" in pieces:
        cover = cover_tops(pieces["cover"], WIDE * settings.unit, settings.tile)
        found = {"bare-kit": layout.atlas(), "bare-mat": layout.mat(), "cover": cover_sheet(cover)}
        layout = Layout(replace(parts, tops=covered(parts.tops, cover)), settings, shade)

    if "window" in pieces:
        inner = corner_sheet(pieces["window"], settings.tile, settings.unit)
        found["corner"] = side_by_side(inner, *(without_thorns(pieces[name]) for name in WHOLE_FEET if name in pieces))

    return {"kit": layout.atlas(), "mat": layout.mat(), "fill": parts.fill,
            "fringe": hanging(parts.fringe, settings.unit), **found}


# The pictures of a step, and what looks wrong in them: a fault here goes on into every tile.
class Made(NamedTuple):
    pictures: Pictures
    marks: list[Mark]


# From the paintings to the files the game reads, one step at a time.
def make_steps(paintings: Pictures, settings: Settings) -> Iterator[Made]:
    sheet, boxes = one_sheet(cut_pieces(paintings, settings), settings.shrink)
    sides = open_sides(set(paintings))
    yield Made({"pieces": sheet}, piece_marks(sheet, boxes, sides, SPOTS))

    pixels = pixel_sheet(sheet, settings.colours)
    yield Made({"pixels": pixels}, pixel_marks(sheet, pixels, settings.unit))

    pieces = {name: used_part(pixels.crop(box), sides.get(name, ""), settings.tile) for name, box in boxes.items()}
    pieces |= {f"whole-{name}": pixels.crop(boxes[name]) for name in sides if name.startswith("foot")}
    decor = [piece for name, piece in pieces.items() if name.startswith(START)]
    tiles = tiles_of(pieces, settings) | ({"decor": decor_sheet(decor)} if decor else {})
    yield Made(tiles, corner_marks(tiles["kit"], settings.tile) if sides else [])


def wear_of(files: Pictures, settings: Settings) -> Wear:
    shade, back = found_shades(files["fill"])
    worn = {name: files[name] for name in FILES}
    if "cover" in files:
        worn |= {"kit": files["bare-kit"], "mat": files["bare-mat"], "cover": files["cover"], "dressed": files["mat"]}

    return Wear(**worn, corner=files.get("corner"),
                shade=colour_of(settings.shade) if settings.shade else shade,
                back=colour_of(settings.back) if settings.back else back)
