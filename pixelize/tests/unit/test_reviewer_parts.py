import pytest
from PIL import Image

from pixelize.app.api import Refused

sent = pytest.importorskip("pixelize.reviewer.sent")
places = pytest.importorskip("pixelize.reviewer.places")


def place(left: int, top: int, right: int, bottom: int) -> dict:
    return {"box": {"left": left, "top": top, "right": right, "bottom": bottom}, "wrong": "w", "fix": "f"}


def test_small_art_goes_out_bigger_and_on_grey():
    out = sent.enlarged(Image.new("RGBA", (50, 100), (200, 30, 30, 128)))

    assert out.zoom == 14 and out.image.size == (700, 1400)
    assert out.image.getpixel((0, 0)) == (155, 70, 74)


def test_a_clear_picture_is_never_paid_for():
    with pytest.raises(Refused, match="nothing drawn"):
        sent.enlarged(Image.new("RGBA", (50, 100)))


def test_art_that_claude_would_shrink_is_refused():
    assert sent.enlarged(Image.new("RGB", (1800, 1800))).zoom == 1
    with pytest.raises(Refused, match="Select a part"):
        sent.enlarged(Image.new("RGB", (4160, 176)))
    with pytest.raises(Refused, match="Select a part"):
        sent.enlarged(Image.new("RGB", (2100, 2100)))


@pytest.mark.parametrize(("box", "area"), [
    ((0, 0, 10, 10), [0, 0, 0, 0]),
    ((10, 10, 30, 21), [1, 1, 2, 2]),
    ((30, 21, 10, 10), [1, 1, 2, 2]),
    ((-50, 5, 9000, 5), [0, 0, 7, 0]),
    ((900, 900, 950, 950), [7, 3, 7, 3]),
])
def test_a_place_always_lands_on_the_art(box, area):
    assert places.in_art(place(*box), 10, (8, 4))["area"] == area


def test_no_more_places_than_asked_for():
    answer = {"places": [place(0, 0, 9, 9)] * 20}

    assert len(places.places_in(answer, 10, (8, 8))) == places.MOST_PLACES
