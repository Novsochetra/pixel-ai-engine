from pixelize.tiles.art import CLEAR
from pixelize.tiles.cover import HIDDEN
from pixelize.tiles.room.grid import DOWN, GROUND, LEFT, RIGHT, UP, Grid
from pixelize.tiles.room.pieces import Half, half_at, lip_of
from pixelize.tiles.room.wear import Box, Sheet

# The fill stops this far inside an open side, under the rim, so a ragged edge stays open.
INSET, TOP_INSET = 4, 2
# How far a cover runs on into a wall, in pixels of a 16 pixel tile.
RUN_IN = 7
# A pillar one block wide is its two sides.
PILLAR = {"colM": ("l", "r")}


def fill_box(half: Half, tile: int) -> Box:
    unit, closed = tile // 16, half.closed
    x, y = half.column * tile, half.row * tile // 2

    return (x + (0 if closed & LEFT else INSET * unit), y + (0 if closed & UP else TOP_INSET * unit),
            x + tile - (0 if closed & RIGHT else INSET * unit), y + tile // 2 - (0 if closed & DOWN else INSET * unit))


# The fill lies in the room's own rows and columns, so it runs on unbroken from block to block.
def lay_fill(sheet: Sheet, box: Box, step: tuple[int, int] = (0, 0)) -> None:
    width, height = sheet.wear.fill.size
    left, top, right, bottom = box
    y = top
    while y < bottom:
        from_y = (y + step[1]) % height
        tall = min(height - from_y, bottom - y)
        x = left
        while x < right:
            from_x = (x + step[0]) % width
            wide = min(width - from_x, right - x)
            sheet.lay("fill", (from_x, from_y, from_x + wide, from_y + tall), x, y)
            x += wide

        y += tall


def lay_rims(sheet: Sheet, half: Half) -> None:
    tile, middle = sheet.wear.tile, sheet.wear.tile // 2
    for side, piece in enumerate(half.quarters):
        if piece == "c":
            continue

        piece = PILLAR.get(piece, (piece, piece))[side]
        picture, column, row = sheet.wear.cell_of(piece, half.column, half.course.top + (2 if piece == "r" else 0))
        x, y = column * tile + side * middle, row * tile + half.is_lower * middle
        sheet.lay(picture, (x, y, x + middle, y + middle), half.column * tile + side * middle, half.row * middle)


def lay_lip(sheet: Sheet, half: Half) -> None:
    tile = sheet.wear.tile
    picture, column, row = sheet.wear.cell_of(lip_of(half.sides), half.column, 0)
    x, y = column * tile, row * tile
    sheet.lay(picture, (x, y, x + tile, y + tile), half.column * tile, half.row * tile // 2 - tile)


# The grass or whatever covers this ground lies over its lip and its walk line. Beside bare ground it ends.
def lay_cover(sheet: Sheet, grid: Grid, half: Half) -> None:
    wear, tile = sheet.wear, sheet.wear.tile
    beside = [grid.at(half.column + across, half.row) == GROUND and grid.is_open(half.column + across, half.row - 1)
              or grid.is_solid(half.column + across, half.row - 1) for across in (-1, 1)]
    x, y = wear.cover_cell(tuple(beside), half.column)
    sheet.lay("cover", (x, y, x + tile, y + 2 * tile), half.column * tile, half.row * tile // 2 - tile)


def is_dressed(sheet: Sheet, grid: Grid, half: Half) -> bool:
    return bool(sheet.wear.cover) and grid.at(half.column, half.row) == GROUND


# Grass goes on into a wall it meets and thins out there: a straight cut beside a wall looks broken off.
def lay_run_in(sheet: Sheet, grid: Grid, half: Half) -> None:
    tile, wide = sheet.wear.tile, RUN_IN * sheet.wear.unit
    x, y = half.column * tile, half.row * tile // 2 - tile
    if grid.is_solid(half.column - 1, half.row - 1):
        sheet.lay("cover", (0, 2 * tile, wide, 4 * tile), x - wide, y)

    if grid.is_solid(half.column + 1, half.row - 1):
        sheet.lay("cover", (2 * tile - wide, 2 * tile, 2 * tile, 4 * tile), x + tile, y)


def lay_tops(sheet: Sheet, grid: Grid, lips: list[Half]) -> None:
    for half in lips:
        if is_dressed(sheet, grid, half):
            lay_run_in(sheet, grid, half)

    for half in lips:
        lay_top(sheet, grid, half)


def lay_top(sheet: Sheet, grid: Grid, half: Half) -> None:
    if not is_dressed(sheet, grid, half):
        lay_lip(sheet, half)

        return

    tile, unit = sheet.wear.tile, sheet.wear.unit
    x, y = half.column * tile, half.row * tile // 2
    sheet.image.paste(CLEAR, (x, y, x + tile, y + HIDDEN * unit))
    lay_cover(sheet, grid, half)


def halves(grid: Grid) -> list[Half]:
    return [half_at(grid, column, row) for column in range(grid.columns) for row in range(grid.rows)
            if grid.is_solid(column, row)]


def wears_lip(grid: Grid, half: Half) -> bool:
    return not half.is_lower and not half.sides & UP and grid.is_open(half.column, half.row - 1)


def is_underside(grid: Grid, half: Half) -> bool:
    return not half.closed & DOWN and grid.is_open(half.column, half.row + 1)
