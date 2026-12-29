from itertools import dropwhile, takewhile

from pixelize.tiles.checks.scene import Scene
from pixelize.tiles.records import Box, Mark

CEILING = "One can see through a gap where the wall meets the ceiling."
FLOOR = "One can see through a gap where the wall meets the floor."
# In pixels of a 16 pixel tile, from the corner: how far it looks into the wall and out of it, the rows
# near it, how deep it looks into the stone, and the rows that a rough edge may leave open.
INTO, OUT, NEAR, DEEP, ROUGH = 6, 2, 6, 8, 4
FEWEST = 4


# The clear pixels of a row that have stone on both sides: air that is open to one side is no gap.
def shut_in(row: list[bool]) -> int:
    from_stone = list(dropwhile(lambda is_solid: not is_solid, row))
    after = list(dropwhile(lambda is_solid: is_solid, from_stone))
    clear = len(list(takewhile(lambda is_solid: not is_solid, after)))

    return clear if clear < len(after) else 0


# Where a wall meets a floor or a ceiling. In a ledge of half a tile there is nothing to look so deep into.
def corners(scene: Scene, down: int) -> list[tuple[int, int, int]]:
    grid = scene.grid

    def is_thick(column: int, row: int) -> bool:
        return grid.is_solid(column, row + down) and grid.meets(column, row + 2 * down)

    return [(column, row, across) for column in range(grid.columns) for row in range(1, grid.rows - 1)
            if grid.is_open(column, row) and is_thick(column, row)
            for across in (-1, 1)
            if 0 <= column + across < grid.columns
            and grid.is_solid(column + across, row) and is_thick(column + across, row)]


class Corner:
    def __init__(self, scene: Scene, corner: tuple[int, int, int], down: int) -> None:
        column, row, across = corner
        self.unit, self.across = scene.unit, across
        self.edge = (column + (1 if across > 0 else 0)) * scene.tile
        self.line = (row + (1 if down > 0 else 0)) * scene.tile // 2
        self.alpha = scene.room.ground.getchannel("A")

    # A row of the corner, from inside the wall out into the open.
    def row(self, down: int) -> list[bool]:
        left, right = self.span()
        y = self.line + down
        if not 0 <= y < self.alpha.height:
            return []

        shown = [value > 0 for value in self.alpha.crop((left, y, right, y + 1)).get_flattened_data()]

        return shown[::-1] if self.across > 0 else shown

    def span(self) -> tuple[int, int]:
        into, out = INTO * self.unit, OUT * self.unit
        left, right = (self.edge - out, self.edge + into) if self.across > 0 else (self.edge - into, self.edge + out)

        return max(left, 0), min(right, self.alpha.width)

    def box(self) -> Box:
        left, right = self.span()

        return left, self.line - NEAR * self.unit, right, self.line + NEAR * self.unit


def under_ceiling(corner: Corner) -> int:
    deep = sum(corner.row(-down).count(False) for down in range(ROUGH * corner.unit + 1, DEEP * corner.unit))

    return deep + sum(shut_in(corner.row(down)) for down in range(-ROUGH * corner.unit, NEAR * corner.unit))


def under_floor(corner: Corner) -> int:
    return sum(corner.row(down).count(False) for down in range(ROUGH * corner.unit, 2 * NEAR * corner.unit))


def gaps(scene: Scene) -> list[Mark]:
    found = []
    for words, down, clear_in in ((CEILING, -1, under_ceiling), (FLOOR, 1, under_floor)):
        for place in corners(scene, down):
            corner = Corner(scene, place, down)
            if clear_in(corner) >= FEWEST * scene.unit ** 2:
                found.append(scene.mark("gap", words, corner.box()))

    return found
