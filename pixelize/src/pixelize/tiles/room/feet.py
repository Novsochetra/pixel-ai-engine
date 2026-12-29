from pixelize.tiles.room.grid import Grid
from pixelize.tiles.room.pieces import Half
from pixelize.tiles.room.strip import is_underside
from pixelize.tiles.room.wear import Sheet

# In the corner picture the whole lower corners come after the inner ones, two tiles each: left, then right. By the
# side of a block: its piece there, the way in, and how many tiles in the picture starts before the block.
PLACES = (("bl", 1, 8, 0), ("br", -1, 10, 1))


# A run of stones begins anywhere in its loop, so beside a corner its first stone is cut. The corner's own whole
# stones lie over that.
def lay_feet(sheet: Sheet, grid: Grid, cells: list[Half]) -> None:
    corner, tile = sheet.wear.corner, sheet.wear.tile
    if not corner or corner.width < 12 * tile:
        return

    for half in cells:
        if not half.is_lower or not is_underside(grid, half):
            continue

        for side, (piece, across, place, before) in enumerate(PLACES):
            if half.quarters[side] == piece and is_run(grid, half, across):
                top = 0 if grid.meets(half.column, half.row - 3) else tile
                x, y = (half.column - before) * tile, (half.row - 3) * tile // 2 + top
                sheet.lay("corner", (place * tile, top, (place + 2) * tile, 2 * tile), x, y)


def is_run(grid: Grid, half: Half, across: int) -> bool:
    beside = half.column + across

    return grid.meets(beside, half.row) and grid.is_open(beside, half.row + 1)
