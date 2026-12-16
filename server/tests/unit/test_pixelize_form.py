import io
from datetime import datetime

import pytest
from PIL import Image
from pixel_data.dashboard.studio import Invalid

from pixel_server.pixelize.pictures import picture_list, save_picture
from pixel_server.pixelize.pixelize_form import pixelize_options, read_form

NOW = datetime(2026, 12, 16, 10, 0, 0)


def picture_bytes(kind: str = "PNG", size: tuple[int, int] = (64, 48)) -> bytes:
    body = io.BytesIO()
    Image.new("RGB", size, (200, 40, 40)).save(body, kind)

    return body.getvalue()


@pytest.fixture
def data(tmp_path):
    save_picture(tmp_path, "Temple.png", picture_bytes(), NOW)

    return tmp_path


def test_the_defaults_follow_its_own_pixels_with_64_colours(data):
    picture, settings = read_form(data, {"picture": "20261216-100000-temple.png"})

    assert picture.name == "20261216-100000-temple.png"
    assert settings.width is None and settings.clear is False
    assert (settings.colours.palette, settings.colours.most) == ("none", 64)


def test_a_width_palette_colours_and_background_are_read(data):
    form = {"picture": "20261216-100000-temple.png", "width": "96", "palette": "pico-8", "colours": "12",
            "background": "clear"}

    _, settings = read_form(data, form)

    assert (settings.width, settings.colours.palette, settings.colours.most, settings.clear) == (96, "pico-8", 12, True)


@pytest.mark.parametrize("change, problem", [
    ({"picture": "../records.sqlite"}, "Choose a picture"),
    ({"picture": "gone.png"}, "Choose a picture"),
    ({"palette": "sepia"}, "palette"),
    ({"colours": "300"}, "Max colours"),
    ({"width": "4"}, "Width"),
    ({"background": "blur"}, "background"),
])
def test_a_form_the_dashboard_would_not_send_is_refused(data, change, problem):
    with pytest.raises(Invalid, match=problem):
        read_form(data, {"picture": "20261216-100000-temple.png", **change})


def test_the_options_allow_up_to_256_colours_and_its_own_pixels():
    options = pixelize_options()

    assert options["colours"] == {"min": 2, "max": 256, "default": 64}
    assert options["widths"][0] == {"value": "auto", "label": "Its own pixels"}


def test_jpeg_and_webp_are_kept_as_png_and_listed_newest_first(tmp_path):
    save_picture(tmp_path, "photo.jpg", picture_bytes("JPEG"), NOW)
    later = save_picture(tmp_path, "krea.webp", picture_bytes("WEBP"), datetime(2026, 12, 16, 11, 0, 0))

    assert later == {"value": "20261216-110000-krea.png", "label": "krea",
                     "src": "/api/files/pictures/20261216-110000-krea.png"}
    assert [entry["label"] for entry in picture_list(tmp_path)["pictures"]] == ["krea", "photo"]
    assert Image.open(tmp_path / "pictures" / "20261216-100000-photo.png").format == "PNG"


def test_the_same_name_twice_in_a_second_keeps_both(tmp_path):
    save_picture(tmp_path, "slime.png", picture_bytes(), NOW)
    again = save_picture(tmp_path, "slime.png", picture_bytes(), NOW)

    assert again["value"] == "20261216-100000-slime-2.png"


def test_what_is_not_a_picture_or_is_too_big_is_refused(tmp_path):
    with pytest.raises(Invalid, match="not a picture"):
        save_picture(tmp_path, "notes.png", b"not a picture", NOW)

    with pytest.raises(Invalid, match="at most 4096"):
        save_picture(tmp_path, "huge.png", picture_bytes(size=(4100, 10)), NOW)


def test_a_picture_is_named_with_its_words_apart(tmp_path):
    added = save_picture(tmp_path, "Pixel Art Adventurer with Sword.png", picture_bytes(), NOW)

    assert added["value"] == "20261216-100000-pixel-art-adventurer-with-sword.png"
    assert added["label"] == "pixel art adventurer with sword"
