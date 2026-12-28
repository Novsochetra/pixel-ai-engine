import pytest
from PIL import Image, ImageDraw
from scenes import FLOOR, SIZE, STONE, block, shot, stone

from scene_checker.boxes import Box, share_inside
from scene_checker.checks import (
    CannotCheck,
    slant,
    walk_line,
)

HIGH = SIZE[1] - FLOOR


def slab(corners: list[tuple[int, int]]) -> Image.Image:
    picture = Image.new("RGBA", SIZE)
    picture.paste((60, 40, 35, 255), (0, FLOOR, *SIZE))
    ImageDraw.Draw(picture).polygon(corners, fill=(225, 210, 180, 255))

    return picture


def test_a_slab_cut_at_a_slant_is_marked(cave):
    marks = slant.find(cave(slab([(100, 160), (200, 160), (180, 180), (100, 180)])))

    assert len(marks) == 1
    assert share_inside(Box(182, 162, 16, 16), marks[0].box) > 0.8


def test_a_slab_cut_straight_is_fine_and_so_is_a_slope_of_earth(cave):
    slanted = slab([(100, 160), (200, 160), (180, 180), (100, 180)])

    assert slant.find(cave(slab([(100, 160), (200, 160), (200, 180), (100, 180)]))) == []
    with pytest.raises(CannotCheck):
        slant.find(cave(slanted, ground=[block(0, FLOOR, 384, HIGH, material="earth")]))


def path_picture(path: tuple[int, int, int], under: tuple[int, int, int]) -> Image.Image:
    picture = Image.new("RGBA", SIZE, (120, 130, 120, 255))
    picture.paste(under, (0, FLOOR, *SIZE))
    picture.paste(path, (0, FLOOR, SIZE[0], FLOOR + 10))

    return picture


def test_a_path_like_what_is_behind_it_is_marked(scan_of):
    walk = [[[0, FLOOR], [384, FLOOR]]]
    hidden = walk_line.find(scan_of(shot("plain.png", path_picture((122, 128, 118), (118, 130, 122))), walk=walk))
    clear = walk_line.find(scan_of(shot("plain.png", path_picture((220, 210, 170), (60, 50, 40))), walk=walk))

    assert [mark.words for mark in hidden] == [walk_line.BOTH]
    assert clear == []


def test_a_thin_light_edge_shows_the_way(scan_of):
    walk = [[[0, FLOOR], [384, FLOOR]]]
    picture = path_picture((122, 128, 118), (118, 130, 122))
    picture.paste((215, 200, 150), (0, FLOOR, SIZE[0], FLOOR + 2))

    assert walk_line.find(scan_of(shot("plain.png", picture), walk=walk)) == []


def test_the_made_up_stone_is_rough_enough_to_test_with():
    assert len(set(stone().convert("RGB").get_flattened_data())) == len(STONE)
