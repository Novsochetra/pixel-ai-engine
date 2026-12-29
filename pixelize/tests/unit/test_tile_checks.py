from dataclasses import replace

import pytest
from PIL import Image, ImageFilter
from tile_art import tiles_from

from pixelize.tiles.checks.every_check import marks_of
from pixelize.tiles.making import wear_of
from pixelize.tiles.room.draw import draw_room
from pixelize.tiles.room.first_room import first_room

CLEAR = (0, 0, 0, 0)
STRIPS = ("wall", "edges")


# What the checks say about a set after `spoil` changed its pictures, and with other settings or another shading.
def found(names, spoil=None, kind="earth", **shading):
    made, settings = tiles_from(*names)
    made = {name: picture.copy() for name, picture in made.items()}
    if spoil:
        spoil(made)

    wear, room = replace(wear_of(made, settings), **shading), first_room()

    return marks_of(wear, draw_room(wear, room), room, replace(settings, kind=kind))


@pytest.mark.parametrize("names", [("pattern",), STRIPS])
def test_a_good_set_gets_no_mark(names):
    assert found(names) == []


def same_stone_again(made):
    made["fill"].paste(made["fill"].crop((100, 60, 130, 90)), (190, 60))


def run_that_starts_again(made):
    fill = made["fill"]
    out = Image.new("RGBA", fill.size)
    out.paste(fill.crop((0, 0, 300, fill.height)), (0, 0))
    out.paste(fill.crop((30, 0, 242, fill.height)), (300, 0))
    made["fill"] = out


def straight_side(made):
    for x in range(0, 128, 16):
        made["mat"].paste(CLEAR, (x, 80, x + 4, 96))
        made["mat"].paste((90, 70, 50, 255), (x + 4, 80, x + 8, 96))


def smooth_wall(made):
    made["fill"] = made["fill"].filter(ImageFilter.GaussianBlur(2)).quantize(32, dither=0).convert("RGBA")


def long_shine(made):
    made["mat"].paste((255, 255, 240, 255), (100, 18, 240, 20))


def dark_walk(made):
    walk = made["mat"].crop((0, 16, 512, 32))
    dark = walk.point(lambda value: value // 5)
    dark.putalpha(walk.getchannel("A"))
    made["mat"].paste(dark, (0, 16))


def dust(made):
    for i in range(6):
        made["mat"].putpixel((40 + 9 * i, 2), (200, 200, 90, 255))


@pytest.mark.parametrize(("spoil", "check"), [
    (same_stone_again, "repeat"), (run_that_starts_again, "seam"), (straight_side, "ruler"), (smooth_wall, "plastic"),
    (long_shine, "plastic"), (dark_walk, "walk"), (dark_walk, "broken"), (dust, "loose")])
def test_each_fault_is_marked(spoil, check):
    marks = [mark for mark in found(STRIPS, spoil) if mark.check == check]

    assert marks and all(mark.words for mark in marks)


def test_a_mark_lies_where_the_room_shows_the_fault():
    left, top, right, bottom = next(mark.box for mark in found(STRIPS, long_shine) if mark.check == "plastic")

    column = (left + right) // 2 // 16

    assert right - left > 100 and bottom - top < 16
    assert first_room()[top // 8][column] == "." and first_room()[bottom // 8][column] == "#"


def test_a_gap_beside_a_wall_and_a_slab_cut_at_a_slant_are_marked():
    assert {mark.check for mark in found(STRIPS, hollow=0)} == {"gap"}
    assert {mark.check for mark in found(STRIPS, kind="stone")} == {"slant"}


# The wall comes round downwards too, but it is not joined there: a painting too low for a deep room shows it.
def test_a_wall_painting_too_low_for_the_room_is_marked():
    def low_wall(made):
        low = made["fill"].crop((0, 0, 512, 96))
        low.paste(low.crop((0, 48, 512, 96)).point(lambda value: min(255, value * 2)), (0, 48))
        made["fill"] = low

    assert "seam" in {mark.check for mark in found(STRIPS, low_wall)}
