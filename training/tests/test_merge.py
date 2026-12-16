from PIL import Image

from pixel_training.merge import merge_colours, oklab


def colours_of(image: Image.Image) -> set[tuple]:
    return {colour for _, colour in image.getcolors(maxcolors=4096)}


def test_white_and_black_sit_at_the_ends_of_lightness():
    assert abs(oklab((255, 255, 255))[0] - 1) < 0.01
    assert abs(oklab((0, 0, 0))[0]) < 0.01


def test_a_small_colour_unlike_the_rest_is_kept():
    image = Image.new("RGB", (40, 40))
    for x in range(40):
        for y in range(40):
            image.putpixel((x, y), (20, 30 + x, 120 + y * 2))
    image.putpixel((10, 10), (40, 200, 60))
    image.putpixel((10, 11), (40, 200, 60))

    merged = merge_colours(image, 4)

    assert len(colours_of(merged)) <= 4
    assert merged.getpixel((10, 10)) == (40, 200, 60)


def test_shades_that_look_alike_become_one():
    image = Image.new("RGB", (4, 1), (200, 30, 30))
    image.putpixel((1, 0), (202, 31, 29))
    image.putpixel((2, 0), (20, 20, 200))
    image.putpixel((3, 0), (21, 19, 202))

    assert len(colours_of(merge_colours(image, 2))) == 2
