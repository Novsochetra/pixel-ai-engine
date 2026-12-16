from PIL import Image

from pixelize.convert import Options, pixelize
from pixelize.palettes import PALETTES, Colours, rgb


def opaque_colours(image: Image.Image) -> set[tuple]:
    return {pixel[:3] for pixel in image.get_flattened_data() if pixel[3]}


def test_the_colour_limit_holds_and_small_eyes_keep_their_colour(character, drift):
    result = pixelize(drift(character), Options(colours=Colours("none", 8)))

    colours = opaque_colours(result.image)
    assert len(colours) <= 8
    assert any(green > red + 80 and green > blue + 80 for red, green, blue in colours)


def test_a_palette_gives_only_its_own_colours(character, drift):
    result = pixelize(drift(character), Options(colours=Colours("pico-8", 6)))

    colours = opaque_colours(result.image)
    assert len(colours) <= 6
    assert colours <= {rgb(code) for code in PALETTES["pico-8"]}


def test_a_photo_is_made_to_the_width_asked_and_keeps_its_shape(photo):
    result = pixelize(photo, Options(width=60))

    assert result.image.size == (60, 40)
    assert result.pixel is None


def test_a_photo_without_a_width_gets_the_default_one(photo):
    assert pixelize(photo).image.width == 128


def test_transparency_stays_and_a_background_can_be_cleared(character):
    see_through = character.convert("RGBA").resize((256, 256), Image.NEAREST)
    see_through.paste((0, 0, 0, 0), (0, 0, 40, 256))

    kept = pixelize(see_through).image
    cleared = pixelize(character.resize((256, 256), Image.NEAREST), Options(clear_background=True)).image

    assert kept.getpixel((0, 10))[3] == 0 and kept.getpixel((12, 12))[3] == 255
    assert cleared.getpixel((0, 0))[3] == 0 and cleared.getpixel((12, 12))[3] == 255
