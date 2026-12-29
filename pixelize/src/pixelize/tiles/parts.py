from dataclasses import dataclass, field

from PIL import Image

from pixelize.tiles.art import (
    columns,
    empty,
    first_solid,
    left_and_right,
    mirrored,
    one_over_other,
    rows,
    upside_down,
)
from pixelize.tiles.ends import rough_columns, straight_columns
from pixelize.tiles.joints import met, slab_ends
from pixelize.tiles.painted import as_painted
from pixelize.tiles.seams import Loop, cut_along_joints, cut_below_joints, looped, looped_down
from pixelize.tiles.settings import STONE, Settings

# All in pixels of a 16 pixel tile.
WIDE = 512
SIDE = 128
FRINGE = 46
# An underside's first rows are the foot of the ground; the fringe starts this far down in them.
ROOT = 11
WALKED = 0.94
# How much a cut through a bright stone costs where the stones lie apart in the dark.
APART = 6
# So much of a lower corner is always its own; past that, the run's stones may take over.
OWN = 6
# The columns in which a side is cut on its inside, and how hard that line is pulled along a winding way: a slab
# is cut along its painted joints alone, and a rim that breaks up into the dark is cut in that dark.
STRAIGHT, WINDING, WHOLE = (8, 14, 0), (6, 16, 14), (11, 16, 0)


@dataclass(frozen=True)
class Parts:
    # Each top is two cells tall, the walk line in its middle.
    tops: dict[str, Image.Image]
    sides: dict[str, Image.Image]
    feet: Image.Image
    fill: Image.Image
    fringe: Image.Image
    # Only a block painted whole has these, its two lower corners.
    foot_ends: dict[str, Image.Image] = field(default_factory=dict)


# The first row that is ground nearly all along: a hero's feet stand on it.
def walk_row(top: Image.Image) -> int:
    alpha = as_painted(top).getchannel("A")
    shares = (sum(1 for value in rows(alpha, y, y + 1).get_flattened_data() if value) / top.width
              for y in range(top.height))

    return next((y for y, share in enumerate(shares) if share > WALKED), 0)


# No hole along the walk line: a column that starts too low moves up to it.
def levelled(top: Image.Image, walk: int) -> Image.Image:
    out, paint = top.copy(), as_painted(top).load()
    for x in range(top.width):
        first = next((y for y in range(walk, top.height) if paint[x, y][3]), walk)
        if first > walk:
            out.paste(empty(1, top.height - walk), (x, walk))
            out.paste(top.crop((x, first, x + 1, top.height)), (x, walk))

    return out


class Cutter:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.unit, self.cell = settings.unit, settings.tile
        square, self.whole = settings.kind == STONE, 0
        self.end_columns, self.inside = (straight_columns, STRAIGHT) if square else (rough_columns, WINDING)

    # One cell over the walk line and one under it, the lower one cut along the painted joints.
    def brow(self, top: Image.Image, walk: int) -> Image.Image:
        padded = rows(levelled(top, walk), walk - self.cell, walk + self.cell)

        return cut_below_joints(padded, 25 * self.unit, 31 * self.unit)

    # A corner wears its top; the side goes on under it.
    def left_end(self, face: Image.Image) -> tuple[Image.Image, Image.Image]:
        cell, unit = self.cell, self.unit
        walk = walk_row(columns(face, cell, face.width))
        ends = self.end_columns(rows(face, walk, face.height), cell, unit)
        at = first_solid(rows(face, walk + 2, walk + 3))[0]
        top = one_over_other(face.crop((at, walk - cell, at + cell, walk)), rows(ends, 0, cell))
        down = Loop(SIDE * unit, 14 * unit, 20 * unit, self.whole)
        side = looped_down(rows(ends, cell, ends.height - 4 * unit), down)

        first, last, wander = self.inside

        return (cut_below_joints(levelled(top, cell), 25 * unit, 31 * unit),
                cut_along_joints(side, first * unit, last * unit, wander))

    def slab_tops(self, top: Image.Image) -> list[Image.Image]:
        walk = walk_row(top)
        spots = self.settings.ends or slab_ends(top, walk, self.cell)

        return [self.brow(columns(top, at, at + self.cell), walk_row(columns(top, at, at + self.cell))) for at in spots]

    def feet(self, hung: Image.Image) -> Image.Image:
        cell, unit = self.cell, self.unit
        ragged = upside_down(cut_below_joints(upside_down(rows(hung, 0, cell)), 11 * unit, 15 * unit))

        return one_over_other(rows(ragged, 0, ROOT * unit), rows(hung, ROOT * unit, cell))

    def foot_ends(self, pieces: dict[str, Image.Image], feet: Image.Image) -> dict[str, Image.Image]:
        first = OWN * self.unit

        return {"l": met(pieces["foot-left"], feet, first),
                "r": mirrored(met(mirrored(pieces["foot-right"]), mirrored(feet), first))}

    def cut(self, pieces: dict[str, Image.Image]) -> Parts:
        is_whole = "foot-left" in pieces
        if is_whole:
            self.end_columns, self.inside, self.whole = rough_columns, WHOLE, APART

        unit, top, under = self.unit, pieces["top"], pieces["underside"]
        (left_top, left), (right_top, right) = self.left_end(pieces["left"]), self.left_end(mirrored(pieces["right"]))
        ends = [left_top, mirrored(right_top)]
        if self.settings.kind == STONE and not is_whole:
            ends = self.slab_tops(top)

        wide, overlap = WIDE * unit, 24 * unit
        level = looped(columns(top, 6 * unit, top.width - 6 * unit), Loop(wide, overlap, 150 * unit, self.whole))
        hung = looped(columns(under, 8 * unit, under.width - 8 * unit), Loop(wide, overlap, 90 * unit, self.whole))

        feet = self.feet(hung)

        return Parts(
            tops={"run": self.brow(level, walk_row(top)), "l": ends[0], "r": ends[1], "one": left_and_right(*ends)},
            sides={"l": left, "r": mirrored(right)},
            feet=feet,
            fill=looped(pieces["wall"], Loop(wide, overlap, 150 * unit)),
            fringe=rows(hung, ROOT * unit, (ROOT + FRINGE) * unit),
            foot_ends=self.foot_ends(pieces, feet) if is_whole else {},
        )
