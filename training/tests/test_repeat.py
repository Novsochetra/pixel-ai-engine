from PIL import Image

from pixel_training.repeat import pixel_size, size_from_curve


def test_a_sprite_scaled_up_sixteen_times_has_pixels_of_sixteen(character):
    assert pixel_size(character.resize((512, 512), Image.NEAREST)) == (16.0, 16.0)


def test_soft_pixels_of_no_whole_size_are_measured(character, paint):
    across, down = pixel_size(paint(character, 15.37))

    assert abs(across - 15.37) < 0.5 and abs(down - 15.37) < 0.5


def test_pixels_that_drift_in_size_are_measured_near_their_typical_size(character, drift):
    across, down = pixel_size(drift(character))

    assert 13 <= across <= 18 and 13 <= down <= 18


def test_a_photo_has_no_pixels_of_its_own(photo):
    assert pixel_size(photo) is None


def test_a_flat_picture_has_no_pixels_of_its_own():
    assert pixel_size(Image.new("RGB", (200, 200), (90, 120, 200))) is None


def curve_with(peaks: dict[int, float]) -> list[float]:
    curve = [1.0, 0.5] + [0.3] * 47
    for lag, height in peaks.items():
        curve[lag] = 0.3 + height

    return curve


def test_a_faint_repeat_still_counts_as_pixels():
    # Regression: ChatGPT's snowy village repeats only 0.04 at its pixel size, under the old bar of
    # 0.05, so it was taken for a photo and blurred to 128 pixels across.
    assert round(size_from_curve(curve_with({7: 0.04}))) == 7


def test_a_bump_that_is_not_half_the_size_is_not_taken_for_half():
    # Regression: in ChatGPT's tileset a bump at 5 was taken for half of a peak at 7, so the rows
    # got a size of 5 and the columns 8, and the tiles came out squeezed.
    assert round(size_from_curve(curve_with({5: 0.025, 7: 0.067}))) == 7
    assert round(size_from_curve(curve_with({4: 0.025, 8: 0.067}))) == 4


def test_a_bump_at_two_is_rounding_not_pixels():
    assert size_from_curve(curve_with({2: 0.2})) is None
