from dataclasses import dataclass
from math import ceil, inf, isfinite

from PIL import Image

from pixelize.tiles.room.grid import GROUND, HOLE, Grid
from pixelize.tiles.shades import Colour

# In pixels of a 16 pixel tile: the ground is lit a course and a half under its surface, then eases into its
# shade over three courses. How deep it is counts from a surface smoothed with six columns either side.
FROM, TO, BAND, REACH = 24, 72, 2, 6
CAST, CAST_SHARE, HOLE_SHARE = 28, 0.42, 0.55


def shaded(image: Image.Image, colour: Colour, mask: Image.Image) -> Image.Image:
    out = Image.composite(Image.new("RGB", image.size, colour), image.convert("RGB"), mask).convert("RGBA")
    out.putalpha(image.getchannel("A"))

    return out


@dataclass(frozen=True)
class Depths:
    # Where each column's ground begins, and where the ceiling over it ends, in half blocks.
    surfaces: list[float]
    ceilings: list[float]


def depths_of(grid: Grid) -> Depths:
    surfaces, ceilings = [], []
    for column in range(grid.columns):
        blocks = [grid.at(column, row) for row in range(grid.rows)]
        ceiling = next((row for row, block in enumerate(blocks) if block != GROUND), grid.rows)
        foot = 0 if ceiling == grid.rows else ceiling
        surface = grid.rows
        while surface > foot and blocks[surface - 1] in (GROUND, HOLE):
            surface -= 1

        while surface < grid.rows and blocks[surface] == HOLE:
            surface += 1

        surfaces.append(surface if surface < grid.rows else inf)
        ceilings.append(ceiling if 0 < ceiling < grid.rows else inf)

    return Depths(surfaces, ceilings)


def smoothed(edges: list[float], column: int) -> float:
    total = weights = 0.0
    for near in range(-REACH, REACH + 1):
        edge = edges[min(max(column + near, 0), len(edges) - 1)]
        if isfinite(edge):
            weight = REACH + 1 - abs(near)
            total, weights = total + edge * 8 * weight, weights + weight

    return total / weights


def share_at(depth: float, most: float) -> float:
    return most * min(1, max(0, (depth - FROM) / (TO - FROM)))


class Shader:
    def __init__(self, grid: Grid, unit: int) -> None:
        self.grid, self.unit = grid, unit
        self.size = grid.columns * 16 * unit, grid.rows * 8 * unit

    def mask(self) -> Image.Image:
        return Image.new("L", self.size)

    # In pixels of a 16 pixel tile.
    def band(self, mask: Image.Image, column: int, rows: tuple[float, float], share: float) -> None:
        left, wide = column * 16 * self.unit, 16 * self.unit
        mask.paste(round(share * 255), (left, round(rows[0]) * self.unit, left + wide, round(rows[1]) * self.unit))

    def ground(self, depths: Depths, most: float) -> Image.Image:
        mask, bottom = self.mask(), self.grid.rows * 8
        for column, surface in enumerate(depths.surfaces):
            if isfinite(surface):
                base = smoothed(depths.surfaces, column)
                for y in range(int(max(surface * 8, ceil(base + FROM))), bottom, BAND):
                    self.band(mask, column, (y, y + BAND), share_at(y - base, most))

        return mask

    # The rock of a ceiling darkens upward from its underside, as the ground does down from its top.
    def ceiling(self, depths: Depths, most: float) -> Image.Image:
        mask = self.mask()
        for column, edge in enumerate(depths.ceilings):
            if isfinite(edge):
                base = smoothed(depths.ceilings, column)
                for y in range(0, ceil(base), BAND):
                    self.band(mask, column, (y, y + BAND), share_at(base - y, most))

        return mask

    def holes(self) -> Image.Image:
        mask = self.mask()
        for column in range(self.grid.columns):
            for row in range(self.grid.rows):
                if self.grid.at(column, row) == HOLE:
                    self.band(mask, column, (row * 8, row * 8 + 8), HOLE_SHARE)

        return mask

    # Under what stands over it a back wall is darker still, easing out.
    def cast(self, column: int, row: int) -> Image.Image:
        mask = self.mask()
        for down in range(0, CAST, BAND):
            self.band(mask, column, (row * 8 + down, row * 8 + down + BAND), CAST_SHARE * (1 - down / CAST))

        return mask
