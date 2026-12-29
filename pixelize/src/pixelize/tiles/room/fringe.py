from collections.abc import Callable
from dataclasses import dataclass
from math import inf

from pixelize.tiles.room.grid import Grid
from pixelize.tiles.room.wear import Sheet

# In pixels of a 16 pixel tile: the fringe starts this far up in the rim it hangs from, stays this far over
# a floor, but shows its tips at least.
ROOT, CLEAR, TIPS = 5, 40, 8
# At an open end it grows from the rounded corner in, two rows a column.
END_GAP, END_TIP, END_SLOPE = 2, 7, 2


@dataclass
class Run:
    row: int
    first: int
    last: int
    room: float


def count_down(row: int, holds: Callable[[int], bool]) -> int:
    end = row
    while holds(end):
        end += 1

    return end - row


# In pixels of a 16 pixel tile, as the rest here.
def room_under(grid: Grid, column: int, row: int) -> float:
    rows = count_down(row + 1, lambda at: grid.is_open(column, at))

    return max(TIPS, rows * 8 - CLEAR) if row + 1 + rows < grid.rows else inf


# Undersides side by side on one row are one run, which hangs no lower than its tightest column.
def runs_of(grid: Grid, undersides: list[tuple[int, int]]) -> list[Run]:
    runs: list[Run] = []
    for row, column in sorted((row, column) for column, row in undersides):
        room = room_under(grid, column, row)
        if runs and runs[-1].row == row and runs[-1].last == column - 1:
            runs[-1].last, runs[-1].room = column, min(runs[-1].room, room)
        else:
            runs.append(Run(row, column, column, room))

    return runs


# How low it may hang so many columns in from an end: from the corner of an open one, or from the foot of the
# stone beside one that a step closes.
def end_limit(grid: Grid, column: int, row: int) -> Callable[[float], float]:
    if grid.is_open(column, row):
        return lambda inward: 0 if inward < END_GAP else END_TIP + inward * END_SLOPE

    foot = count_down(row + 1, lambda at: grid.is_solid(column, at)) * 8

    return lambda inward: foot + END_TIP + inward * END_SLOPE


def lay_run(sheet: Sheet, grid: Grid, run: Run) -> None:
    unit, tile, (width, height) = sheet.wear.unit, sheet.wear.tile, sheet.wear.fringe.size
    ends = (run.first - 1, run.last + 1)
    from_left, from_right = (end_limit(grid, column, run.row) for column in ends)
    # Over the hollows of a wall that stands beside it, or one would see through between the two.
    before, after = (0 if grid.is_open(column, run.row + 1) else sheet.wear.hollow * unit for column in ends)
    left, wide = run.first * tile, (run.last - run.first + 1) * tile
    y = (run.row + 1) * tile // 2 - ROOT * unit
    # With less room than it is tall its tips stay and its root goes up into the rock, so no tip is cut.
    tall = int(min(height, (run.room + ROOT) * unit))
    for i in range(-before, wide + after):
        shown = int(min(tall, from_left(i // unit) * unit, from_right((wide - 1 - i) // unit) * unit))
        at = (left + i) % width
        sheet.lay("fringe", (at, height - tall, at + 1, height - tall + max(shown, 0)), left + i, y)


def lay_fringes(sheet: Sheet, grid: Grid, undersides: list[tuple[int, int]]) -> None:
    for run in runs_of(grid, undersides):
        lay_run(sheet, grid, run)
