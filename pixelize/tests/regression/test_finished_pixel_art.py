from PIL import Image

from pixelize.convert import pixelize
from pixelize.native import is_finished


def test_finished_pixel_art_keeps_its_size_and_pixels(character):
    # Regression: a finished 128x128 knight, opened again, was taken for enlarged art with pixels of
    # about 7 and came out 17x17.
    result = pixelize(character)

    assert result.image.size == character.size and result.pixel == 1.0
    assert result.image.convert("RGB").tobytes() == character.tobytes()


def test_finished_pixel_art_keeps_its_clear_pixels(character):
    sprite = character.convert("RGBA")
    sprite.paste((0, 0, 0, 0), (0, 0, 6, 32))

    image = pixelize(sprite).image

    assert image.getpixel((0, 10)) == (0, 0, 0, 0) and image.getpixel((12, 12))[3] == 255


def test_enlarged_drifting_and_photographed_pictures_are_not_finished(character, drift, photo):
    assert not is_finished(character.resize((128, 128), Image.NEAREST))
    assert not is_finished(drift(character))
    # Saved with 256 colours, a model's picture has few colours too, but still no one-pixel details.
    assert not is_finished(drift(character).quantize(256))
    assert not is_finished(photo)
