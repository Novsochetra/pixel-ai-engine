from PIL import Image

from pixel_training.grid import edge_profile, find_axis, find_grid


def test_a_sprite_scaled_up_by_a_whole_number_has_a_grid_from_the_corner(character):
    grid = find_grid(character.resize((512, 512), Image.NEAREST), 32)

    assert abs(grid.x.size - 16) < 0.01 and abs(grid.y.size - 16) < 0.01
    assert grid.x.start == 0 and grid.y.start == 0


def test_pixels_of_no_whole_size_on_a_shifted_grid_are_found(character, paint):
    picture = paint(character, 15.37, (13, 21))

    grid = find_grid(picture, 32)

    assert abs(grid.x.size - 15.37) < 0.05 and abs(grid.y.size - 15.37) < 0.05
    assert abs(grid.x.start - 13) < 1.5
    assert abs(grid.y.start - 21 % 15.37) < 1.5


def test_the_true_size_wins_over_half_of_it(character):
    profile = edge_profile(character.resize((384, 384), Image.NEAREST))

    assert abs(find_axis(profile, 12).size - 12) < 0.01


def test_a_picture_without_pixels_has_no_grid():
    gradient = Image.linear_gradient("L").resize((256, 256)).convert("RGB")

    assert find_grid(gradient, 32) is None
    assert find_grid(Image.new("RGB", (256, 256), (90, 90, 90)), 32) is None
