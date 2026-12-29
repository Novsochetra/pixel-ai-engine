from dataclasses import dataclass

from pixelize.tiles.room.grid import DOWN, LEFT, RIGHT, UP, Course, Grid

# The atlas's cells: row, first column, how many side by side.
CELLS = {
    "lipL": (0, 0, 1), "lip": (0, 1, 4), "lipR": (0, 5, 1), "lipOne": (0, 6, 1),
    "tl": (1, 0, 1), "t": (1, 1, 4), "tr": (1, 5, 1), "colT": (1, 6, 1), "single": (1, 7, 1),
    "l": (2, 0, 2), "innerTL": (2, 2, 1), "innerTR": (2, 3, 1), "innerBL": (2, 4, 1), "innerBR": (2, 5, 1),
    "r": (2, 6, 2),
    "c": (3, 0, 8),
    "bl": (4, 0, 1), "b": (4, 1, 4), "br": (4, 5, 1), "colB": (4, 6, 1), "colM": (4, 7, 1),
    "capL": (5, 0, 1), "capM": (5, 1, 4), "capR": (5, 5, 1),
    "halfL": (9, 0, 1), "halfM": (9, 1, 4), "halfR": (9, 5, 1), "halfOne": (9, 6, 1),
    "riserL": (10, 0, 2), "riserR": (10, 2, 2),
}
# The piece of a cell by the sides where it meets its own material.
BY_SIDES = ("single", "colB", "capL", "bl", "colT", "colM", "tl", "l", "capR", "br", "capM", "b", "tr", "r", "t", "c")
TREADS = {0: "halfOne", RIGHT: "halfL", LEFT: "halfR", LEFT | RIGHT: "halfM"}


# One half row of a block: what its left and its right quarter are laid from.
@dataclass(frozen=True)
class Half:
    column: int
    row: int
    is_lower: bool
    sides: int
    course: Course
    quarters: tuple[str, str]

    @property
    def is_tread(self) -> bool:
        return self.course.rows == 1 and not self.sides & (UP | DOWN)

    # A course's top is open only in its upper half, its foot only in its lower one, or in a tread.
    @property
    def closed(self) -> int:
        return self.sides | (UP if self.is_lower else 0) | (0 if self.is_lower or self.is_tread else DOWN)


def sides_of(grid: Grid, column: int, row: int, course: Course) -> int:
    beside = (LEFT if grid.meets(column - 1, row) else 0) | (RIGHT if grid.meets(column + 1, row) else 0)
    over = UP if grid.meets(column, course.top - 1) else 0

    return beside | over | (DOWN if grid.meets(column, course.top + course.rows) else 0)


# A quarter whose two sides meet but whose diagonal is open is the inner corner there.
def quarter(grid: Grid, half: Half, across: int) -> str:
    level, side = (DOWN if half.is_lower else UP), (LEFT if across < 0 else RIGHT)
    diagonal = grid.meets(half.column + across, half.row + (1 if half.is_lower else -1))
    if half.sides & level and half.sides & side and not diagonal:
        return f"inner{'B' if half.is_lower else 'T'}{'L' if across < 0 else 'R'}"

    return BY_SIDES[half.sides]


# Each side of a top course by how far the ground beside it drops: a block or more, half a block, or none.
def top_quarter(grid: Grid, half: Half, across: int) -> str:
    column, top = half.column + across, half.course.top
    if grid.meets(column, top):
        inner = quarter(grid, half, across)

        return inner if inner.startswith("inner") else "t"

    hand = "l" if across < 0 else "r"

    return f"t{hand}" if grid.is_open(column, top + 1) else f"riser{hand.upper()}"


def half_at(grid: Grid, column: int, row: int) -> Half:
    course = grid.course(column, row)
    is_lower = row > course.top or (course.rows == 1 and course.top != course.run_top)
    half = Half(column, row, is_lower, sides_of(grid, column, row, course), course, ("c", "c"))
    if half.is_tread:
        quarters = (TREADS[half.sides],) * 2
    else:
        is_top = course.top == course.run_top and half.sides & (UP | DOWN) == DOWN
        pick = top_quarter if is_top else quarter
        quarters = tuple(pick(grid, half, across) for across in (-1, 1))

    return Half(column, row, is_lower, half.sides, course, quarters)


def lip_of(sides: int) -> str:
    return {LEFT | RIGHT: "lip", LEFT: "lipR", RIGHT: "lipL", 0: "lipOne"}[sides & (LEFT | RIGHT)]
