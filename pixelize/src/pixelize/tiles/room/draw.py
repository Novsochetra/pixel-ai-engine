from dataclasses import dataclass

from PIL import Image

from pixelize.tiles.art import empty
from pixelize.tiles.room.corners import lay_corners
from pixelize.tiles.room.feet import lay_feet
from pixelize.tiles.room.fringe import lay_fringes
from pixelize.tiles.room.grid import HOLE, SOLIDS, WATER, Grid
from pixelize.tiles.room.shade import Shader, depths_of, shaded
from pixelize.tiles.room.strip import fill_box, halves, is_underside, lay_fill, lay_rims, lay_tops, wears_lip
from pixelize.tiles.room.wear import Laid, Sheet, Wear

# A back wall is the same stone a little out of step with the ground in front, and goes on this far behind it.
STEP, TUCK = (40, 24), 8
# The room's water is only a stand-in: the game draws its own.
WATER_TONE = (84, 150, 176, 120)


@dataclass(frozen=True)
class Room:
    image: Image.Image
    # The ground alone, with no shade, wall or water: what the checks look at.
    ground: Image.Image
    laid: list[Laid]


def lay_ground(sheet: Sheet, grid: Grid) -> Image.Image:
    cells, depths = halves(grid), depths_of(grid)
    for half in cells:
        lay_fill(sheet, fill_box(half, sheet.wear.tile))
        lay_rims(sheet, half)

    lay_fringes(sheet, grid, [(half.column, half.row) for half in cells if is_underside(grid, half)])
    lips = [half for half in cells if wears_lip(grid, half)]
    deep = [half for half in lips if half.row > depths.surfaces[half.column]]
    lay_corners(sheet, grid)
    lay_feet(sheet, grid, cells)
    lay_tops(sheet, grid, deep)
    plain = sheet.image.copy()
    shader = Shader(grid, sheet.wear.unit)
    for mask in (shader.ground(depths, sheet.wear.depth_most), shader.ceiling(depths, sheet.wear.depth_most)):
        sheet.image = shaded(sheet.image, sheet.wear.shade, mask)

    on_top = Sheet(sheet.wear, plain)
    for each in (sheet, on_top):
        lay_tops(each, grid, [half for half in lips if half not in deep])

    return on_top.image


def tucked(box: tuple[int, int, int, int], grid: Grid, column: int, row: int) -> tuple[int, int, int, int]:
    by = [TUCK if grid.is_solid(column + across, row + down) else 0
          for across, down in ((-1, 0), (0, -1), (1, 0), (0, 1))]

    return box[0] - by[0], box[1] - by[1], box[2] + by[2], box[3] + by[3]


def lay_walls(wear: Wear, grid: Grid, size: tuple[int, int]) -> Image.Image:
    sheet, unit = Sheet(wear, empty(*size)), wear.unit
    behind = Grid(grid.lines, SOLIDS + HOLE)
    cells = [half for half in halves(behind) if grid.at(half.column, half.row) == HOLE]
    for half in cells:
        box = tucked(tuple(edge // unit for edge in fill_box(half, wear.tile)), grid, half.column, half.row)
        lay_fill(sheet, tuple(max(edge, 0) * unit for edge in box), (STEP[0] * unit, STEP[1] * unit))

    for half in cells:
        lay_rims(sheet, half)

    lay_tops(sheet, grid, [half for half in cells if wears_lip(behind, half)])

    shader = Shader(grid, unit)
    image = shaded(sheet.image, wear.back, Image.new("L", size, round(wear.back_share * 255)))
    image = shaded(image, wear.shade, shader.holes())
    for half in cells:
        if grid.is_solid(half.column, half.row - 1):
            image = shaded(image, wear.shade, shader.cast(half.column, half.row))

    return image


def lay_water(image: Image.Image, grid: Grid, tile: int) -> Image.Image:
    water = empty(*image.size)
    for row in range(grid.rows):
        for column in range(grid.columns):
            if grid.at(column, row) == WATER:
                x, y = column * tile, row * tile // 2
                water.paste(WATER_TONE, (x, y, x + tile, y + tile // 2))

    return Image.alpha_composite(image, water)


def draw_room(wear: Wear, lines: list[str]) -> Room:
    grid = Grid(lines)
    size = grid.columns * wear.tile, grid.rows * wear.tile // 2
    front = Sheet(wear, empty(*size))
    ground = lay_ground(front, grid)
    image = Image.alpha_composite(lay_walls(wear, grid, size), front.image)

    return Room(lay_water(image, grid, wear.tile), ground, front.laid)
