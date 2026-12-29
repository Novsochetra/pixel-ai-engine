import pytest
from tile_art import tiles_from

from pixelize.app.api import Refused
from pixelize.tiles.decor import Placed, decor_boxes, lay_decor
from pixelize.tiles.making import wear_of
from pixelize.tiles.room.draw import draw_room
from pixelize.tiles.room.edit import edited_room
from pixelize.tiles.room.first_room import first_room
from pixelize.tiles.room.grid import Grid

FLAT = ["." * 12] * 8 + ["#" * 12] * 4


def drawn(lines):
    return draw_room(wear_of(*tiles_from("pattern")), lines).image


def test_strokes_lay_blocks_one_after_another():
    strokes = [{"block": "bare", "area": [2, 6, 4, 7]}, {"block": "air", "area": [3, 6, 3, 6]}]
    room = edited_room(FLAT, {"strokes": strokes})

    assert room[6] == "..=.=......." and room[7] == "..===......."
    assert edited_room(room, {"reset": True}) == first_room()


@pytest.mark.parametrize("strokes", [
    "all", [{}], [{"block": "lava", "area": [0, 0, 1, 1]}], [{"block": "air"}],
    [{"block": "air", "area": [0, 0, 12, 1]}], [{"block": "air", "area": [3, 0, 2, 1]}]])
def test_a_bad_stroke_is_refused(strokes):
    with pytest.raises(Refused):
        edited_room(FLAT, {"strokes": strokes})


def test_a_course_is_two_rows_or_one_where_half_a_block_is_left():
    grid = Grid(["....", "#...", "#...", "#...", "...."])

    assert grid.course(0, 2).rows == 2 and grid.course(0, 3).rows == 1


def test_the_ground_goes_on_past_the_border():
    assert Grid(FLAT).is_solid(-1, 9) and Grid(FLAT).is_open(-1, 0) and Grid(FLAT).meets(3, 12)


def test_bare_ground_wears_no_grass():
    grass, bare = drawn(FLAT), drawn([line.replace("#", "=") for line in FLAT])

    def is_grass(red, green, blue, alpha):
        return alpha and green > red and green > 1.8 * blue

    def grass_in(room):
        return sum(1 for pixel in room.get_flattened_data() if is_grass(*pixel))

    assert grass_in(grass) > 200 and grass_in(bare) == 0


def test_decor_lies_over_the_room_and_may_be_mirrored():
    room, sheet = drawn(FLAT), tiles_from("pattern", "decor")[0]["decor"]
    boxes = decor_boxes(sheet)
    left, top, right, bottom = boxes[0]
    piece = sheet.crop(boxes[0])

    laid = lay_decor(room, sheet, boxes, [Placed(1, 1, 20, 5)])
    turned = lay_decor(room, sheet, boxes, [Placed(1, 1, 20, 5, True)])
    area = (20, 5, 20 + right - left, 5 + bottom - top)
    assert laid.crop(area).tobytes() != room.crop(area).tobytes()
    assert laid.tobytes() != turned.tobytes() and piece.getbbox()
