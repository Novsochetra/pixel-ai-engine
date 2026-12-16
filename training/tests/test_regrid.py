from PIL import Image, ImageFilter

from pixel_training.grid import Axis, Grid
from pixel_training.regrid import cell_colours, fit

WHITE = (255, 255, 255)
RED = (200, 30, 30)


def test_each_cell_takes_the_colour_of_its_middle_not_its_blurred_edge():
    small = Image.new("RGB", (4, 1), WHITE)
    small.putpixel((1, 0), RED)
    picture = small.resize((40, 10), Image.NEAREST).filter(ImageFilter.BoxBlur(2))

    cells = cell_colours(picture, Grid(Axis(10, 0), Axis(10, 0)))

    assert cells.size == (4, 1)
    assert cells.getpixel((1, 0)) == RED
    assert cells.getpixel((3, 0)) == WHITE


def test_a_smaller_sprite_is_put_in_the_middle():
    small = Image.new("RGB", (2, 2), RED)

    sprite = fit(small, 6)

    assert sprite.size == (6, 6)
    assert sprite.getpixel((2, 2)) == RED and sprite.getpixel((3, 3)) == RED


def test_a_character_on_a_bigger_grid_is_cut_out_whole():
    small = Image.new("RGB", (10, 10), WHITE)
    small.paste(RED, (1, 2, 4, 6))

    sprite = fit(small, 6)

    assert sprite.size == (6, 6)
    assert sum(1 for x in range(6) for y in range(6) if sprite.getpixel((x, y)) == RED) == 12


def test_a_character_bigger_than_the_sprite_is_scaled_down_to_fit():
    small = Image.new("RGB", (12, 12), WHITE)
    small.paste(RED, (1, 1, 11, 11))

    sprite = fit(small, 5)

    assert sprite.size == (5, 5)
    assert sprite.getpixel((2, 2)) == RED
