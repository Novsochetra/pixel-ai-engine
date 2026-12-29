from dataclasses import dataclass
from itertools import product

from pixelize.tiles.room.grid import Grid
from pixelize.tiles.room.strip import INSET, lay_fill
from pixelize.tiles.room.wear import Sheet

# In pixels of a 16 pixel tile: how much of a run the corner's stones take the place of.
ARM = 8
TALLEST = 2
# Each inner corner by the way from its open block to the solid ones: down or up, then left or right.
FACES = {(1, 1): 0, (1, -1): 1, (-1, 1): 2, (-1, -1): 3}


@dataclass(frozen=True)
class Corner:
    column: int
    row: int
    down: int
    across: int

    # Solid blocks round an open one. A ledge of half a tile has no room for the stones.
    def is_there(self, grid: Grid) -> bool:
        beside, under = self.column + self.across, self.row + self.down

        return (0 <= beside < grid.columns and grid.is_open(self.column, self.row) and grid.is_solid(beside, self.row)
                and all(grid.is_solid(column, under) and grid.meets(column, under + self.down)
                        for column in (self.column, beside)))

    # Where the open block meets the solid ones, in room pixels.
    def at(self, tile: int) -> tuple[int, int]:
        return (self.column + (self.across > 0)) * tile, (self.row + (self.down > 0)) * tile // 2


# The runs end where the corner begins, and would show the rest of a cut stone behind it.
def clear_arms(sheet: Sheet, corner: Corner) -> None:
    tile, unit, (x, y) = sheet.wear.tile, sheet.wear.unit, corner.at(sheet.wear.tile)
    arms = (((x, x - corner.across * ARM * unit), (y + corner.down * INSET * unit, y + corner.down * tile)),
            ((x + corner.across * INSET * unit, x + corner.across * tile), (y, y - corner.down * ARM * unit)))
    for across, down in arms:
        (left, right), (top, bottom) = sorted(across), sorted(down)
        lay_fill(sheet, (max(left, 0), max(top, 0), right, min(bottom, sheet.image.height)))


# How many half tiles of stone go up the wall: the wall's last half tile is its own top's.
def height_of(grid: Grid, corner: Corner) -> int:
    beside = corner.column + corner.across
    rows = (corner.row - (up + 1) * corner.down for up in range(TALLEST))

    return next((up for up, row in enumerate(rows) if not grid.is_solid(beside, row)), TALLEST)


def lay_corner(sheet: Sheet, grid: Grid, corner: Corner) -> None:
    tile, place, (x, y) = sheet.wear.tile, 2 * FACES[corner.down, corner.across], corner.at(sheet.wear.tile)
    tall = height_of(grid, corner) * tile // TALLEST
    top, bottom = (tile - tall, 2 * tile) if corner.down > 0 else (0, tile + tall)
    if tall == tile:
        clear_arms(sheet, corner)

    sheet.lay("corner", (place * tile, top, (place + 2) * tile, bottom), x - tile, y - tile + top)


def lay_corners(sheet: Sheet, grid: Grid) -> None:
    if not sheet.wear.corner:
        return

    for column, row, face in product(range(grid.columns), range(grid.rows), FACES):
        corner = Corner(column, row, *face)
        if corner.is_there(grid):
            lay_corner(sheet, grid, corner)
