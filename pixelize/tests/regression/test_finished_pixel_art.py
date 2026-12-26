from PIL import Image, ImageChops

from pixelize.convert import pixelize
from pixelize.native import is_finished

WHITE = (255, 255, 255)


def on_clear(character: Image.Image) -> Image.Image:
    sprite = character.convert("RGBA")
    paper = Image.new("RGB", character.size, WHITE)
    drawn = ImageChops.difference(character, paper).convert("L").point(lambda value: 255 if value else 0)
    sprite = Image.composite(sprite, Image.new("RGBA", character.size), drawn)

    return sprite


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


def test_an_effect_of_broad_shapes_and_few_sparks_keeps_its_size(character):
    # Regression: a fire of 480x64, broad flames with a few one-pixel sparks, came out 83x11.
    effect = on_clear(character).resize((128, 128), Image.NEAREST)
    for spark in range(12):
        effect.putpixel((6 + spark * 10, 5 + spark % 3), (250, 200, 40, 255))

    assert pixelize(effect).image.size == effect.size


def test_enlarged_drifting_and_photographed_pictures_are_not_finished(character, drift, photo):
    assert not is_finished(character.resize((128, 128), Image.NEAREST))
    assert not is_finished(drift(character))
    # Saved with 256 colours, a model's picture has few colours too, but still no one-pixel details.
    assert not is_finished(drift(character).quantize(256))
    assert not is_finished(photo)


def test_an_enlarged_sprite_on_clear_is_not_finished(character):
    assert not is_finished(on_clear(character).resize((128, 128), Image.NEAREST))
