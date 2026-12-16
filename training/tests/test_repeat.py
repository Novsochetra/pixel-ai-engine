from PIL import Image

from pixel_training.repeat import pixel_size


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
