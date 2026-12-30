import io
import json
import zipfile

import pytest
from PIL import Image

from pixelize.app.animation import animation
from pixelize.app.api import Refused, png_url


def sequence(kind):
    sheet = Image.new("RGBA", (8, 4))
    sheet.putpixel((0, 0), (255, 0, 0, 255))
    sheet.putpixel((6, 2), (0, 255, 0, 255))
    frames = [{"x": x, "y": 0, "width": 4, "height": 4, "ms": ms} for x, ms in [(0, 80), (4, 150)]]
    return {"format": kind, "frames": frames, "png": png_url(sheet)}


@pytest.mark.parametrize("kind", ["gif", "webp"])
def test_loop_keeps_transparency_and_timing(kind):
    data, mime = animation(sequence(kind))
    assert mime == f"image/{kind}"
    loop = Image.open(io.BytesIO(data))
    assert loop.n_frames == 2
    assert loop.convert("RGBA").getpixel((0, 0)) == (255, 0, 0, 255)
    assert loop.info["duration"] == 80
    loop.seek(1)
    frame = loop.convert("RGBA")
    assert frame.getpixel((0, 0))[3] == 0
    assert frame.getpixel((2, 2)) == (0, 255, 0, 255)
    assert loop.info["duration"] == 150


def test_zip_has_full_sheet_and_ordered_frames():
    given = sequence("zip")
    data, _ = animation(given)
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        assert json.loads(archive.read("animation.json"))["frames"] == given["frames"]
        assert Image.open(io.BytesIO(archive.read("sheet.png"))).size == (8, 4)


@pytest.mark.parametrize("bad", [{"ms": False}, {"width": -1}, {"x": 5}, {"ms": 0}])
def test_refuse_invalid_cells(bad):
    given = sequence("gif")
    given["frames"][0].update(bad)
    with pytest.raises(Refused):
        animation(given)


@pytest.mark.parametrize("kind", ["gif", "webp", "zip"])
def test_one_shot_export(kind):
    data, _ = animation({**sequence(kind), "loop": False})
    if kind == "zip":
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            assert json.loads(archive.read("animation.json"))["loop"] is False
    else:
        image = Image.open(io.BytesIO(data))
        assert image.info.get("loop") == (1 if kind == "webp" else None)
