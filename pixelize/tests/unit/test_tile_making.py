import pytest
from PIL import Image
from tile_art import decor, pattern, tiles_from, wall

from pixelize.app.api import Refused
from pixelize.tiles.cutting import cut_pieces, is_enough
from pixelize.tiles.decor import decor_boxes
from pixelize.tiles.making import make_steps
from pixelize.tiles.settings import Settings

GAME = {"kit": (128, 176), "mat": (512, 96)}


@pytest.mark.parametrize("names", [("pattern",), ("wall", "edges")])
def test_a_set_has_the_games_files_in_the_games_layout_and_few_colours(names):
    made, settings = tiles_from(*names)

    assert {name: made[name].size for name in GAME} == GAME
    assert made["fill"].width == made["fringe"].width == 512

    tiles = [made[name] for name in ("kit", "mat", "fill", "fringe")]
    colours = {pixel[:3] for tile in tiles for pixel in tile.get_flattened_data() if pixel[3] == 255}
    assert 4 < len(colours) <= settings.colours


def test_a_block_painted_whole_also_gives_bare_tiles_a_cover_and_corner_stones():
    made, _ = tiles_from("pattern")

    assert made["bare-mat"].size == made["mat"].size and made["bare-mat"].tobytes() != made["mat"].tobytes()
    assert made["corner"].size == (192, 32) and made["cover"].width == 512


def test_a_tile_of_32_pixels_is_twice_as_large():
    *_, tiles = make_steps({"pattern": pattern()}, Settings(tile=32))

    assert tiles.pictures["kit"].size == (256, 352) and tiles.pictures["mat"].size == (1024, 192)


def test_decor_is_cut_into_its_pieces():
    pieces = cut_pieces({"pattern": pattern(), "decor": decor()}, Settings())
    made, _ = tiles_from("pattern", "decor")

    assert len([name for name in pieces if name.startswith("decor-")]) == 3
    assert len(decor_boxes(made["decor"])) == 3


def test_what_is_not_enough_or_too_small_is_refused():
    assert is_enough({"pattern"}) and is_enough({"wall", "edges"})
    assert not is_enough({"wall"}) and not is_enough({"decor"})

    with pytest.raises(Refused):
        list(make_steps({"wall": wall(), "edges": Image.new("RGB", (400, 300), (255, 0, 255))}, Settings()))
