from PIL import Image

from pixelize.mcp.letters import letters_text, palette_text
from pixelize.mcp.preview import GAP, MARGIN, changed_pixels, close_up, previews, repeated

RED = (200, 30, 30, 255)
CLEAR = (0, 0, 0, 0)


def test_changes_are_counted_and_framed_with_erased_pixels():
    before = Image.new("RGBA", (10, 10), RED)
    after = before.copy()
    after.putpixel((2, 3), CLEAR)
    after.putpixel((5, 6), (0, 0, 0, 255))

    assert changed_pixels(before, after) == (2, (2, 3, 6, 7))
    assert changed_pixels(before, before) == (0, None)


def test_a_black_pixel_made_clear_is_a_change():
    before = Image.new("RGBA", (4, 4), (0, 0, 0, 255))
    after = before.copy()
    after.putpixel((1, 1), CLEAR)

    assert changed_pixels(before, after) == (1, (1, 1, 2, 2))


def test_a_close_up_enlarges_each_pixel_beside_its_rulers():
    image = Image.new("RGBA", (8, 8), CLEAR)
    image.putpixel((5, 6), RED)

    shown = close_up(image, (4, 4, 8, 8), 20)

    assert shown.size == (MARGIN + 80, MARGIN + 80)
    assert shown.getpixel((MARGIN + 30, MARGIN + 50)) == RED[:3]
    assert shown.getpixel((MARGIN + 50, MARGIN + 50)) != RED[:3]


def test_a_small_change_shows_before_and_after_and_the_whole_picture():
    before = Image.new("RGBA", (64, 64), RED)
    after = before.copy()
    after.putpixel((30, 30), CLEAR)

    pair, whole = previews(before, after)

    zoom = (whole.width - MARGIN) // 64
    assert zoom == 12 and pair.width == 2 * (MARGIN + 13 * 24) + GAP


def test_a_change_of_the_whole_picture_needs_no_second_one():
    assert len(previews(Image.new("RGBA", (16, 16), RED), Image.new("RGBA", (16, 16), CLEAR))) == 1


def test_letters_name_each_pixel_and_its_colour():
    image = Image.new("RGBA", (3, 2), RED)
    image.putpixel((1, 1), CLEAR)
    image.putpixel((2, 1), (0, 0, 0, 255))

    text = letters_text(image, 7, 9)

    assert "a=#c81e1e, b=#000000" in text and text.endswith("y9: aaa\ny10: a_b")
    assert palette_text(image) == "2 colours, most used first: #c81e1e x4, #000000 x1"
    assert "Too much" in letters_text(Image.new("RGBA", (200, 200), RED), 0, 0)


def test_a_tile_is_repeated_three_by_three_with_no_gap():
    tile = Image.new("RGBA", (4, 2), CLEAR)
    tile.putpixel((3, 1), RED)
    tiles = repeated(tile)

    assert tiles.size == (12, 6)
    assert [(x, y) for y in range(6) for x in range(12) if tiles.getpixel((x, y)) == RED] == [
        (x, y) for y in (1, 3, 5) for x in (3, 7, 11)]
