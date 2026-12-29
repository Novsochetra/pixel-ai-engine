import base64
import io

import pytest
from PIL import Image

from pixelize.app.api import Refused, options, pixelize_request, read_settings
from pixelize.own_palettes import OwnPalettes

OWN = OwnPalettes()


def png_of(sprite: Image.Image, scale: int = 8) -> bytes:
    body = io.BytesIO()
    sprite.resize((sprite.width * scale, sprite.height * scale), Image.NEAREST).save(body, "PNG")

    return body.getvalue()


def test_the_options_list_every_palette_with_its_colours():
    palettes = {palette["value"]: palette for palette in options(OWN)["palettes"]}

    assert palettes["none"]["colours"] == []
    assert palettes["pico-8"]["label"] == "PICO-8 (16)"
    assert palettes["game-boy"]["colours"] == ["#081820", "#346856", "#88c070", "#e0f8d0"]
    assert options(OWN)["colours"] == {"min": 2, "max": 256, "default": 64}


def test_settings_come_from_the_address():
    settings = read_settings("palette=pico-8&colours=12&width=96&background=clear", OWN)

    assert (settings.width, settings.colours.palette, settings.colours.most, settings.clear_background) == (
        96, "pico-8", 12, True)
    assert read_settings("", OWN).width is None


@pytest.mark.parametrize("query, problem", [
    ("palette=sepia", "palette"),
    ("colours=1", "Max colours"),
    ("width=4", "Width"),
    ("width=wide", "Width"),
])
def test_settings_the_page_would_not_send_are_refused(query, problem):
    with pytest.raises(Refused, match=problem):
        read_settings(query, OWN)


def test_a_picture_comes_back_as_pixel_art_in_a_png(character):
    answer = pixelize_request("colours=8", png_of(character), OWN)

    assert (answer["width"], answer["height"], answer["pixel"]) == (32, 32, 8.0)
    picture = Image.open(io.BytesIO(base64.b64decode(answer["png"].split(",", 1)[1])))
    assert picture.size == (32, 32) and answer["colours"] <= 8


def test_what_is_not_a_picture_is_refused():
    with pytest.raises(Refused, match="not a picture"):
        pixelize_request("", b"hello", OWN)
