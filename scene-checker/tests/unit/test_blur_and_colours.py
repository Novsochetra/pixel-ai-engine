import pytest
from PIL import Image, ImageFilter
from scenes import ground_picture, larger, shot, stone

from scene_checker.boxes import Box, share_inside
from scene_checker.checks import CannotCheck, blur, colours, loose, pixel_size, repeats, shine

CALM = (90, 80, 70, 255)


def test_clean_pixel_art_has_no_marks(scan_of):
    scan = scan_of()

    assert [mark for find in (blur.find, loose.find, pixel_size.find, repeats.find, shine.find)
            for mark in find(scan)] == []


def test_a_blurred_part_is_marked(scan_of):
    picture = stone()
    soft = larger(stone((24, 24), seed=3), 4).filter(ImageFilter.GaussianBlur(2))
    picture.paste(soft, (128, 64))

    marks = blur.find(scan_of(shot("ground.png", picture, "ground")))

    assert len(marks) == 1
    assert share_inside(marks[0].box, Box(120, 56, 112, 112)) == 1


def test_a_half_clear_edge_is_marked(scan_of):
    picture = ground_picture()
    picture.paste((90, 80, 70, 128), (64, 146, 128, 150))

    marks = blur.find(scan_of(shot("ground.png", picture, "ground")))

    assert [mark.words for mark in marks] == [blur.HALF_CLEAR]


def test_too_many_colours_in_one_place(scan_of):
    picture = ground_picture()
    many = Image.new("RGB", (64, 64))
    many.putdata([(at % 64 * 4, at // 64 * 4, 90) for at in range(64 * 64)])
    picture.paste(many, (128, 150))

    assert len(colours.find(scan_of(shot("ground.png", picture, "ground")))) == 1
    assert colours.find(scan_of(shot("ground.png", ground_picture(), "ground"))) == []


def test_colours_need_a_picture_of_only_the_ground(scan_of):
    with pytest.raises(CannotCheck):
        colours.find(scan_of())


def test_mist_on_a_screen_is_not_a_blurred_picture_but_a_soft_screen_is(scan_of):
    picture = stone()
    misty = picture.copy()
    misty.paste(larger(stone((24, 24), seed=3), 4).filter(ImageFilter.GaussianBlur(2)), (128, 64))
    soft = larger(stone((96, 54), seed=3), 4).filter(ImageFilter.GaussianBlur(2))

    assert blur.find(scan_of(shot("full.png", misty, "full"))) == []
    assert blur.find(scan_of(shot("full.png", soft, "full"))) != []
