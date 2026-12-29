from dataclasses import dataclass
from math import inf, pi, sin

from PIL import Image

from pixelize.tiles.art import CLEAR, columns, light_of, side_by_side, turned
from pixelize.tiles.painted import as_painted

NEXT_STEP = 70
# The winds of a winding line: how many in its length, and how wide each is, as a share.
WINDS = ((3, 0.22), (7, 0.16), (13, 0.1))
PAINTED_UNIT = 10


# The cheapest way down through the columns, at most one aside a row.
def best_line(cost: list[list[float]]) -> list[int]:
    totals = [cost[0]]
    for row in cost[1:]:
        above = [inf, *totals[-1], inf]
        totals.append([value + min(above[x:x + 3]) for x, value in enumerate(row)])

    line = [totals[-1].index(min(totals[-1]))]
    for total in reversed(totals[:-1]):
        low = max(0, line[-1] - 1)
        near = total[low:line[-1] + 2]
        line.append(low + near.index(min(near)))

    return line[::-1]


def difference(one: tuple, other: tuple) -> int:
    return sum(abs(a - b) for a, b in zip(one, other, strict=True))


# Two pictures side by side, the second over the first's last columns, parted where they are most alike, or in the
# dark between their stones: a bright pixel on the line costs so much more than two that differ.
def joined(left: Image.Image, right: Image.Image, overlap: int, whole: float = 0) -> Image.Image:
    edge = left.width - overlap
    old, new = columns(left, edge, left.width), columns(right, 0, overlap)
    before, after = as_painted(old).load(), as_painted(new).load()
    cost = [[difference(before[x, y], after[x, y]) + whole * (light_of(before[x, y]) + light_of(after[x, y]))
             for x in range(overlap)] for y in range(old.height)]
    for y, at in enumerate(best_line(cost)):
        if at:
            new.paste(old.crop((0, y, at, y + 1)), (0, y))

    return side_by_side(columns(left, 0, edge), new, columns(right, overlap, right.width))


# How long a loop is, how wide its joins are, where in the picture more of it begins, and how much a cut through a
# bright stone costs.
@dataclass(frozen=True)
class Loop:
    long: int
    overlap: int
    step: int
    whole: float = 0


# So many columns that join themselves: the picture, then more of it from another place, then round.
def looped(part: Image.Image, loop: Loop) -> Image.Image:
    out, wide, overlap, whole, step = part, loop.long, loop.overlap, loop.whole, loop.step
    while out.width < wide + overlap:
        out = joined(out, columns(part, step % (part.width // 2), part.width), overlap, whole)
        step += NEXT_STEP

    out = columns(out, 0, wide + overlap)
    round_again = joined(out, columns(out, 0, overlap), overlap, whole)

    return side_by_side(columns(round_again, wide, wide + overlap), columns(round_again, overlap, wide))


def looped_down(part: Image.Image, loop: Loop) -> Image.Image:
    return turned(looped(turned(part), loop))


# A winding way down that comes round where it began, as a share of the room it has.
def winding(y: int, tall: int) -> float:
    around = 2 * pi * y / tall

    return 0.5 + sum(share * sin(turns * around + turns) for turns, share in WINDS)


def clear_past(part: Image.Image, first: int, line: list[int]) -> Image.Image:
    out = part.copy()
    for y, at in enumerate(line):
        out.paste(CLEAR, (first + at + 1, y, part.width, y + 1))

    return out


# Clears all past a line that runs along the painted dark joints between two columns. Where the paint has no
# joint the line would run straight down; a wander pulls it along a winding way instead.
def cut_along_joints(part: Image.Image, first: int, last: int, wander: float = 0) -> Image.Image:
    pixels = as_painted(part).load()
    wide = last - first
    cost = [[(light_of(pixels[x, y]) if pixels[x, y][3] else 255)
             + wander * abs(x - first - winding(y, part.height) * wide) * PAINTED_UNIT / wide
             for x in range(first, last)] for y in range(part.height)]

    return clear_past(part, first, best_line(cost))


def cut_below_joints(part: Image.Image, first: int, last: int) -> Image.Image:
    return turned(cut_along_joints(turned(part), first, last))
