import pytest
from PIL import Image, ImageDraw
from tile_art import MAGENTA, decor, pattern, tiles_from

from pixelize.tiles import pattern as cutting_blocks
from pixelize.tiles.checks.cuts import painting_marks
from pixelize.tiles.cutting import settings_for
from pixelize.tiles.making import make_steps, wear_of
from pixelize.tiles.painting import SAMPLE, cleared, groups, whole_box
from pixelize.tiles.room.draw import draw_room
from pixelize.tiles.settings import PAINTED, Settings
from pixelize.tiles.whole import grown

BLOCK = ["..........."] * 4 + ["...#####..."] * 6 + ["..........."] * 4
STONE, GRASS = (150, 112, 82), (150, 160, 50)


def marks_in(paintings, **settings):
    steps = make_steps(paintings, settings_for(set(paintings), Settings(**settings)))

    return [mark for step in steps for mark in step.marks]


# The box of a piece came from every fourth pixel, and the dark outline between two of those was cut off.
def test_a_thin_outline_is_inside_the_box_of_its_piece():
    picture = Image.new("RGBA", (80, 80))
    ImageDraw.Draw(picture).rectangle((13, 13, 62, 62), (20, 10, 10, 255))

    assert whole_box(picture, groups(picture, SAMPLE)[0]) == (13, 13, 63, 63)


# Paint mixed with the pink ground was made a cold grey, and came out as a blue dot of a plant in the grass.
@pytest.mark.parametrize("paint", [STONE, GRASS])
def test_a_rim_takes_the_colour_of_the_paint_beside_it(paint):
    picture = Image.new("RGB", (60, 60), MAGENTA)
    draw = ImageDraw.Draw(picture)
    draw.rectangle((19, 19, 41, 41), (110, 80, 120))
    draw.rectangle((20, 20, 40, 40), paint)

    assert cleared(picture).getpixel((19, 30)) == (*paint, 255)


def test_good_paintings_get_no_mark_before_the_room():
    paintings = {"pattern": pattern(), "decor": decor()}

    assert painting_marks(paintings) == [] and marks_in(paintings) == []


# The pieces were cut along a ruler, right through the stones, and nothing said so.
def test_a_stone_cut_straight_is_marked_in_the_cut_pieces(monkeypatch):
    monkeypatch.setattr(cutting_blocks, "cut_free", lambda block, box, sides: block.crop(grown(box, sides, PAINTED)))
    marks = marks_in({"pattern": pattern()})

    assert ("cut", "pieces", "pieces") in {(mark.check, mark.step, mark.picture) for mark in marks}


def test_a_painting_that_runs_off_its_picture_is_marked():
    marks = painting_marks({"decor": decor().crop((160, 0, 1536, 1024))})

    assert {(mark.check, mark.step, mark.picture) for mark in marks} == {("border", "paintings", "painting-decor")}


# A run of stones begins anywhere in its loop, so its first stone was cut beside each lower corner.
def test_whole_stones_lie_over_both_lower_corners():
    room = draw_room(wear_of(*tiles_from("pattern")), BLOCK)
    laid = [part.source[0] // 16 for part in room.laid if part.picture == "corner"]

    assert sorted(laid) == [8, 10]
