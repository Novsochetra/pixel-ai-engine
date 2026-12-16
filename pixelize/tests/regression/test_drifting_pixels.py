from PIL import Image

from pixelize.convert import pixelize


def share_alike(got: Image.Image, want: Image.Image) -> float:
    pairs = zip(got.convert("RGB").get_flattened_data(), want.convert("RGB").get_flattened_data(), strict=True)
    same = sum(1 for one, other in pairs if max(abs(a - b) for a, b in zip(one, other, strict=True)) < 40)

    return same / (want.width * want.height)


def test_pixels_that_drift_in_size_are_rebuilt_one_for_one(character, drift):
    # Regression: Krea's pixels are 13 to 18 picture pixels wide with no straight grid through the
    # picture, so the sprite snap found no grid and cut it into even blocks, which smeared it.
    result = pixelize(drift(character))

    # Nothing says how many pixels an area of one flat colour holds, so a row more or less there is
    # allowed; everything else must come back.
    assert abs(result.image.width - 32) <= 2 and abs(result.image.height - 32) <= 2
    assert result.pixel is not None
    assert share_alike(result.image.resize(character.size, Image.NEAREST), character) >= 0.95
