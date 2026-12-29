import pytest
from PIL import Image

from pixelize.tiles.checks.cleaning import pixel_marks

STONE = (150, 112, 82, 255)


def pieces():
    return Image.new("RGBA", (80, 80), STONE), Image.new("RGBA", (40, 40), STONE)


def test_clean_pixels_get_no_mark():
    assert pixel_marks(*pieces(), 1) == []


@pytest.mark.parametrize(("check", "colour", "size"), [
    ("missing", (0, 0, 0, 0), 2), ("pink", (200, 60, 190, 255), 2), ("colour", (60, 112, 82, 255), 12),
])
def test_a_bad_spot_is_marked_where_it_is(check, colour, size):
    sheet, pixels = pieces()
    box = (10, 12, 10 + size, 12 + size)
    pixels.paste(colour, box)

    mark = next(mark for mark in pixel_marks(sheet, pixels, 1) if mark.check == check)
    assert mark.step == "pixels" and mark.box[0] >= box[0] and mark.box[1] >= box[1]
    assert mark.box[2] <= box[2] and mark.box[3] <= box[3]


def test_one_rough_pixel_is_no_fault():
    sheet, pixels = pieces()
    pixels.putpixel((10, 10), (0, 0, 0, 0))

    assert pixel_marks(sheet, pixels, 1) == []
