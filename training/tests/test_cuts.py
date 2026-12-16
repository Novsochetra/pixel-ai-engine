from PIL import Image

from pixel_training.cuts import even_cuts, flexible_cuts, read_cells
from pixel_training.grid import edge_profile

WIDTHS = [5, 4, 6, 5, 4, 6, 5, 5, 4, 6]


def striped(widths: list[int]) -> Image.Image:
    image = Image.new("RGB", (sum(widths), 6))
    left = 0
    for index, width in enumerate(widths):
        image.paste((220, 40, 40) if index % 2 else (40, 40, 220), (left, 0, left + width, 6))
        left += width

    return image


def test_even_cuts_split_a_length_into_cells_as_equal_as_can_be():
    assert even_cuts(10, 4) == [0, 2, 5, 8, 10]
    assert even_cuts(12, 3) == [0, 4, 8, 12]


def test_flexible_cuts_land_on_every_edge_of_pixels_that_change_width():
    edges = [sum(WIDTHS[:index]) for index in range(len(WIDTHS) + 1)]

    assert flexible_cuts(edge_profile(striped(WIDTHS)), 5.0) == edges


def test_a_sliver_of_a_pixel_at_the_edge_is_not_a_pixel_of_its_own():
    cuts = flexible_cuts(edge_profile(striped([1, *WIDTHS])), 5.0)

    assert cuts[0] == 1 and len(cuts) == len(WIDTHS) + 1


def test_a_cell_takes_its_middle_colour_and_is_either_clear_or_solid():
    picture = Image.new("RGBA", (8, 4), (200, 30, 30, 255))
    picture.paste((0, 0, 0, 0), (4, 0, 8, 4))
    picture.putpixel((3, 0), (0, 0, 255, 255))

    cells = read_cells(picture, [0, 4, 8], [0, 4])

    assert cells.getpixel((0, 0)) == (200, 30, 30, 255)
    assert cells.getpixel((1, 0))[3] == 0
