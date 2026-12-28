import pytest
from PIL import Image
from scenes import SIZE, STONE, ground_picture, larger, shot, stone

from scene_checker.boxes import Box, share_inside
from scene_checker.checks import loose, pixel_size, repeats, shine

CALM = (90, 80, 70, 255)


def calm() -> Image.Image:
    return Image.new("RGBA", SIZE, CALM)


def test_a_part_with_larger_pixels_is_marked(scan_of):
    picture = stone()
    picture.paste(larger(stone((48, 48), seed=2), 2), (96, 48))

    marks = pixel_size.find(scan_of(shot("plain.png", picture)))

    assert [mark.box for mark in marks] == [Box(96, 48, 96, 96)]
    assert "2 times larger" in marks[0].words


def test_a_part_with_smaller_pixels_is_marked_when_the_rest_is_large(scan_of):
    picture = larger(stone((192, 108)), 2)
    picture.paste(stone((96, 96), seed=2), (96, 48))

    marks = pixel_size.find(scan_of(shot("full.png", picture, "full")))

    assert [mark.box for mark in marks] == [Box(96, 48, 96, 96)]
    assert "2 times smaller" in marks[0].words


@pytest.mark.parametrize("times", [2, 3, 4])
def test_a_picture_that_is_all_one_size_is_fine(scan_of, times):
    assert pixel_size.find(scan_of(shot("plain.png", larger(stone((144, 96)), times)))) == []


def test_a_tile_five_times_in_a_row_is_marked(scan_of):
    picture = stone()
    tile = stone((32, 48), seed=4)
    for at in range(5):
        picture.paste(tile, (64 + at * 32, 48))

    marks = repeats.find(scan_of(shot("plain.png", picture)))

    assert [mark.box for mark in marks] == [Box(64, 48, 160, 48)]
    assert "5 times" in marks[0].words


def test_a_tile_twice_is_no_pattern(scan_of):
    picture = stone()
    for at in range(2):
        picture.paste(stone((32, 48), seed=4), (64 + at * 32, 48))

    assert repeats.find(scan_of(shot("plain.png", picture))) == []


def test_one_long_clean_light_line_is_plastic(scan_of):
    picture = calm()
    picture.paste((220, 210, 190), (60, 100, 160, 101))

    marks = shine.find(scan_of(shot("plain.png", picture)))

    assert len(marks) == 1
    assert share_inside(Box(60, 100, 100, 1), marks[0].box) == 1


def test_a_light_line_with_chips_and_stains_is_not(scan_of):
    picture = calm()
    for start in range(60, 160, 15):
        picture.paste((220, 210, 190), (start, 100, start + 11, 101))

    assert shine.find(scan_of(shot("plain.png", picture))) == []


def test_a_wide_light_area_is_not_a_shine(scan_of):
    picture = calm()
    picture.paste((220, 210, 190), (60, 100, 160, 110))

    assert shine.find(scan_of(shot("plain.png", picture))) == []


def test_many_loose_pixels_are_dirt_and_one_is_a_star(scan_of):
    dirty, starry = calm(), calm()
    for at in range(10):
        dirty.putpixel((100 + at * 4, 80 + at % 3 * 5), (240, 240, 240, 255))
    starry.putpixel((100, 80), (240, 240, 240, 255))

    assert [mark.words for mark in loose.find(scan_of(shot("plain.png", dirty)))] == [loose.DIRT]
    assert loose.find(scan_of(shot("plain.png", starry))) == []


def test_crumbs_beside_a_cut_out_are_marked(scan_of):
    picture = ground_picture()
    for x in (100, 104, 109):
        picture.putpixel((x, 120), (*STONE[4], 255))

    marks = loose.find(scan_of(shot("ground.png", picture, "ground")))

    assert [mark.words for mark in marks] == [loose.CRUMBS]
