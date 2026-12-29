from PIL import Image

from pixelize.tiles.art import (
    CLEAR,
    columns,
    empty,
    laid,
    left_and_right,
    mirrored,
    one_over_other,
    rows,
    split,
    split_down,
    upper_and_lower,
)
from pixelize.tiles.inner import made_corners, with_shade
from pixelize.tiles.parts import Parts
from pixelize.tiles.settings import STONE, Settings
from pixelize.tiles.shades import Colour

ROUND_TOP, ROUND_FOOT, ROUND_TREAD = (1,), (4, 2, 1), (3, 1)


# Lays a set's parts out as the game reads them: the atlas `kit-` and the long runs `mat-`.
class Layout:
    def __init__(self, parts: Parts, settings: Settings, shade: Colour) -> None:
        self.parts, self.shade = parts, shade
        # A block painted whole has its own corners, of whatever it is made.
        self.square = settings.kind == STONE and not parts.foot_ends
        self.unit, self.cell, self.half = settings.unit, settings.tile, settings.tile // 2
        self.lips = {name: rows(top, 0, self.cell) for name, top in parts.tops.items()}
        self.walk = {name: rows(top, self.cell, 2 * self.cell) for name, top in parts.tops.items()}

    # Clears what a round left corner leaves out, from the corner's own row (`at`) on, up or down.
    def rounded(self, cell: Image.Image, steps: tuple[int, ...], foot_at: int | None = None) -> Image.Image:
        out = cell.copy()
        for i, count in enumerate(count * self.unit for count in steps for _ in range(self.unit)):
            y = i if foot_at is None else foot_at - 1 - i
            out.paste(CLEAR, (0, y, count, y + 1))

        return out

    # A side's own stones, with the top over them, and the foot under them. The right is made as a left one.
    def corners(self, hand: str) -> tuple[Image.Image, Image.Image]:
        face = mirrored if hand == "r" else Image.Image.copy
        side = face(self.parts.sides[hand])
        top = laid(self.rounded(rows(side, 0, self.cell), ROUND_TOP), face(self.walk[hand]))
        if self.parts.foot_ends:
            return face(top), self.parts.foot_ends[hand]

        foot = face(columns(self.parts.feet, 0, self.cell))
        foot.paste(CLEAR, (0, 0, 6 * self.unit, self.cell))
        under = laid(foot, rows(side, side.height - self.cell, side.height))

        return face(top), face(self.rounded(under, ROUND_FOOT, self.cell))

    # A slab of stone ends straight at a wall, so only the soft shade is left there.
    def inner(self) -> list[Image.Image]:
        parts = self.parts
        corners = [empty(self.cell, self.cell)] * 4 if self.square else made_corners(self.walk, parts, self.unit)

        return with_shade(corners, self.shade, self.unit)

    # A whole ledge: the top over the last rows of the underside.
    def ledge(self, top: Image.Image, foot: Image.Image, tall: int) -> Image.Image:
        return laid(rows(foot, self.cell - tall, self.cell), rows(top, self.cell, self.cell + tall))

    def tread(self, top: Image.Image, foot: Image.Image, ends: str = "") -> Image.Image:
        out = self.ledge(top, foot, self.half)
        for face in [Image.Image.copy] * ("l" in ends) + [mirrored] * ("r" in ends):
            out = face(self.rounded(face(out), ROUND_TREAD, self.half))

        return one_over_other(out, empty(out.width, self.half))

    # The first course beside a drop of half a block.
    def riser(self, corner: Image.Image, top: Image.Image, inner: Image.Image) -> Image.Image:
        if self.square:
            return corner

        lower = one_over_other(empty(self.cell, self.half), rows(inner, 0, self.half))

        return upper_and_lower(corner, laid(top, lower))

    def atlas(self) -> Image.Image:
        cell, tops, sides = self.cell, self.parts.tops, self.parts.sides
        four = [columns(part, 0, 4 * cell) for part in (tops["run"], self.parts.feet)]
        strips = rows(four[0], 0, cell), rows(four[0], cell, 2 * cell), four[1]
        lips, runs, feet = (split(strip, cell) for strip in strips)
        (tl, bl), (tr, br) = self.corners("l"), self.corners("r")
        lone, base = laid(left_and_right(tl, tr), self.walk["one"]), left_and_right(bl, br)
        inner = self.inner()
        left, right = (split_down(sides[hand], cell) for hand in "lr")

        return self.grid([
            [self.lips["l"], *lips, self.lips["r"], self.lips["one"]],
            [tl, *runs, tr, lone, laid(upper_and_lower(lone, base), self.walk["one"])],
            [*left[:2], *inner, *right[:2]],
            split(self.parts.fill.crop((0, 0, 8 * cell, cell)), cell),
            [bl, *feet, br, base, left_and_right(left[0], right[0])],
            [laid(upper_and_lower(tl, bl), self.walk["l"]), *split(self.ledge(*four, cell), cell),
             laid(upper_and_lower(tr, br), self.walk["r"])],
            [], [], [],
            [self.tread(tops["l"], bl, "l"), *split(self.tread(*four), cell), self.tread(tops["r"], br, "r"),
             self.tread(tops["one"], base, "lr")],
            [self.riser(tl, runs[0], inner[0]), self.riser(tl, runs[1], inner[0]),
             self.riser(tr, runs[2], inner[1]), self.riser(tr, runs[3], inner[1])],
        ], 8)

    def mat(self) -> Image.Image:
        run, foot, cell = self.parts.tops["run"], self.parts.feet, self.cell
        long = [self.lips["run"], self.walk["run"], foot, self.ledge(run, foot, cell), self.tread(run, foot)]
        sides = [piece for hand in "lr" for piece in split_down(self.parts.sides[hand], cell)]

        return self.grid([*(split(strip, cell) for strip in long), sides], run.width // cell)

    def grid(self, lines: list[list[Image.Image]], across: int) -> Image.Image:
        out = empty(across * self.cell, len(lines) * self.cell)
        for y, line in enumerate(lines):
            for x, cell in enumerate(line):
                out.paste(cell, (x * self.cell, y * self.cell))

        return out
