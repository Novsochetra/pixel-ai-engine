from dataclasses import dataclass

AIR, GROUND, BARE, HOLE, WATER = ".", "#", "=", "o", "~"
# Ground wears the set's cover, such as grass; bare ground is the same stone without it.
SOLIDS = GROUND + BARE
BLOCKS = {GROUND: "Ground", BARE: "Bare ground", AIR: "Air", HOLE: "Hole in a wall", WATER: "Water"}
UP, RIGHT, DOWN, LEFT = 1, 2, 4, 8


# A course is one block of a column, counted from the top of its run: two rows, or one where only half is left.
@dataclass(frozen=True)
class Course:
    top: int
    rows: int
    run_top: int


# The room's blocks as the game's grid: a row is half a block tall, as heights step by half a block.
# Past its border the ground goes on, so no edge shows there.
class Grid:
    def __init__(self, lines: list[str], solids: str = SOLIDS) -> None:
        self.lines, self.solids = lines, solids
        self.columns, self.rows = len(lines[0]), len(lines)

    def at(self, column: int, row: int) -> str | None:
        inside = 0 <= row < self.rows

        return self.lines[row][min(max(column, 0), self.columns - 1)] if inside else None

    def is_solid(self, column: int, row: int) -> bool:
        block = self.at(column, row)

        return block is not None and block in self.solids

    def meets(self, column: int, row: int) -> bool:
        block = self.at(column, row)

        return block is None or block in self.solids

    def is_open(self, column: int, row: int) -> bool:
        return not self.meets(column, row)

    def course(self, column: int, row: int) -> Course:
        run_top = row
        while self.is_solid(column, run_top - 1):
            run_top -= 1

        top = row - (row - run_top) % 2

        return Course(top, 2 if self.meets(column, top + 1) else 1, run_top)
