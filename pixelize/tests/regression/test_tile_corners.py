from itertools import product

import pytest
from tile_art import tiles_from

from pixelize.tiles.checks.every_check import marks_of
from pixelize.tiles.making import wear_of
from pixelize.tiles.room.corners import FACES, Corner, height_of
from pixelize.tiles.room.draw import draw_room
from pixelize.tiles.room.grid import Grid
from pixelize.tiles.room.sample import sample

TILE = 16
WALL = ["#...........#"] * 8 + ["#############"] * 6
STEP = ["............."] * 5 + ["......#######"] * 2 + ["#############"] * 6


def corners_of(grid):
    every = (Corner(column, row, *face) for column, row, face in product(range(grid.columns), range(grid.rows), FACES))

    return [corner for corner in every if corner.is_there(grid)]


# A wall's last stone was cut off flat where the wall meets the floor, and the grass began with a straight cut.
def test_whole_stones_lie_where_a_wall_meets_the_floor():
    room = draw_room(wear_of(*tiles_from("pattern")), WALL)
    corners = [part for part in room.laid if part.picture == "corner"]

    assert len(corners_of(Grid(WALL))) == len(corners) == 2
    assert all(part.source[3] - part.source[1] == 2 * TILE for part in corners)


@pytest.mark.parametrize(("lines", "half_tiles"), [(WALL, 2), (STEP, 1)])
def test_a_corner_stone_is_no_taller_than_the_step_it_lies_at(lines, half_tiles):
    grid = Grid(lines)

    assert [height_of(grid, corner) for corner in corners_of(grid)] == [half_tiles] * len(corners_of(grid))


# The room must also show what the game does today, which knows no corner stones.
def test_a_set_seen_as_the_game_lays_it_has_no_corner_stones():
    made, settings = tiles_from("pattern")
    plain = {name: made[name] for name in ("kit", "mat", "fill", "fringe")}

    assert not [part for part in draw_room(wear_of(plain, settings), WALL).laid if part.picture == "corner"]


# A slab was cut flat at a step with no outline: each end of a lone block needs its painted dark edge.
def test_a_whole_block_has_a_dark_outline_on_every_side():
    block = sample(wear_of(*tiles_from("pattern")), "=")
    pixels, (_, top, _, bottom) = block.load(), block.getbbox()
    rows = [block.crop((0, y, block.width, y + 1)).getbbox() for y in range(top + 6, bottom - 6)]
    ends = [pixels[edge, top + 6 + i] for i, box in enumerate(rows) for edge in (box[0], box[2] - 1)]

    dark = [pixel for pixel in ends if sum(pixel[:3]) < 260]
    assert len(dark) > 0.8 * len(ends)


THIN = ["............."] * 3 + ["###.......###"] * 4 + ["#############"] + ["............."] * 5


# A corner stone cleared its place under a ledge of half a block too, and left a bare dark square in the air.
def test_nothing_is_laid_in_the_air_under_a_thin_ledge():
    room = draw_room(wear_of(*tiles_from("pattern")), THIN)
    floor = 8 * TILE // 2

    assert room.ground.crop((3 * TILE, floor + 4, 10 * TILE, floor + 4 * TILE)).getbbox() is None


# The look for gaps went through a thin ledge and saw the sky under it.
def test_a_thin_ledge_at_a_wall_gets_no_mark():
    made, settings = tiles_from("pattern")
    wear = wear_of(made, settings)

    assert not [mark for mark in marks_of(wear, draw_room(wear, THIN), THIN, settings) if mark.check == "gap"]
