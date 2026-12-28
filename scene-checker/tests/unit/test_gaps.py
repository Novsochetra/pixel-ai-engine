import pytest
from PIL import Image
from scenes import FLOOR, SIZE, block, ground_picture, stone, thing

from scene_checker.boxes import Box, share_inside
from scene_checker.checks import (
    CannotCheck,
    gaps,
)

HIGH = SIZE[1] - FLOOR


def with_hole(box: tuple[int, int, int, int]) -> Image.Image:
    picture = ground_picture()
    picture.paste((0, 0, 0, 0), box)

    return picture


def test_a_slot_through_solid_ground_is_a_gap(cave):
    marks = gaps.find(cave(with_hole((200, 170, 203, 190))))

    assert len(marks) == 1
    assert share_inside(Box(200, 170, 3, 20), marks[0].box) == 1


def test_a_slot_where_a_wall_meets_a_ceiling_is_a_gap(cave):
    # A wall from top to bottom with a ceiling beside it: two blocks, and a hole where they meet.
    picture = Image.new("RGBA", SIZE)
    picture.paste(stone((96, 216)), (0, 0))
    picture.paste(stone((288, 60)), (96, 0))
    picture.paste((0, 0, 0, 0), (90, 40, 96, 54))

    marks = gaps.find(cave(picture, ground=[block(0, 0, 96, 216), block(96, 0, 288, 60)]))

    assert len(marks) == 1


def test_a_rough_edge_is_no_gap(cave):
    picture = ground_picture()
    for x in range(0, SIZE[0], 7):
        picture.paste((0, 0, 0, 0), (x, FLOOR, x + 3, FLOOR + 3))

    assert gaps.find(cave(picture)) == []


def test_the_ragged_side_of_a_pillar_is_no_gap(cave):
    picture = Image.new("RGBA", SIZE)
    picture.paste(stone((60, 216)), (100, 0))
    picture.paste((0, 0, 0, 0), (150, 60, 160, 110))

    assert gaps.find(cave(picture, ground=[block(100, 0, 60, 216)])) == []


def test_a_dent_between_two_stones_of_a_rim_is_no_gap(cave):
    picture = ground_picture()
    picture.paste((0, 0, 0, 0), (200, FLOOR, 214, FLOOR + 8))

    assert gaps.find(cave(picture)) == []


def test_a_deep_slot_open_at_the_top_is_a_gap(cave):
    assert len(gaps.find(cave(with_hole((200, FLOOR, 204, FLOOR + 30))))) == 1


def test_a_large_hole_with_ground_all_round_is_a_gap(cave):
    assert len(gaps.find(cave(with_hole((150, 160, 200, 200))))) == 1


def test_a_hole_behind_a_thing_or_under_water_is_not_seen(cave):
    picture = with_hole((200, 170, 203, 190))

    assert gaps.find(cave(picture, things=[thing("statue", (190, 150, 40, 60))])) == []
    assert gaps.find(cave(picture, water=[{"x": 150, "y": 160, "width": 100, "height": 50}])) == []


def test_gaps_need_the_solid_blocks(scan_of):
    with pytest.raises(CannotCheck):
        gaps.find(scan_of())


def pillar(right_side: list[tuple[int, int]]) -> Image.Image:
    picture = ground_picture()
    picture.paste(stone((40, 150)), (344, 0))
    for at, (width, high) in enumerate(right_side):
        picture.paste((0, 0, 0, 0), (SIZE[0] - width, 10 + at * high, SIZE[0], 10 + (at + 1) * high))

    return picture


def test_a_pillar_at_the_edge_of_a_picture_keeps_its_rough_side(cave):
    ragged = pillar([(3, 20), (1, 20), (3, 20)])

    assert gaps.find(cave(ragged, ground=[block(344, 0, 40, 150)])) == []
    assert gaps.find(cave(ragged, ground=[block(344, 0, 42, 150)])) == []


def test_a_bent_rim_is_judged_from_a_clear_place(cave):
    picture = Image.new("RGBA", SIZE)
    picture.paste(stone((60, 216)), (100, 0))
    picture.paste((0, 0, 0, 0), (145, 60, 160, 70))
    picture.paste((0, 0, 0, 0), (154, 70, 160, 90))
    picture.paste((0, 0, 0, 0), (145, 90, 160, 100))

    assert gaps.find(cave(picture, ground=[block(100, 0, 60, 216)])) == []
