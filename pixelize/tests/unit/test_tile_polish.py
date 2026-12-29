import pytest
from PIL import Image
from tile_art import decor, edges, pattern, tiles_from, wall

from pixelize.tiles.cutting import settings_for
from pixelize.tiles.making import sheet_of, tiles_from_pixels
from pixelize.tiles.painted import words_of
from pixelize.tiles.polish.polisher import Polisher, plain
from pixelize.tiles.polish.shaded import share_of, split, unshaded, word_of
from pixelize.tiles.settings import Settings

RED = word_of((255, 0, 0))
PAINTINGS = {"pattern": pattern, "wall": wall, "edges": edges, "decor": decor}


def polisher_for(*names: str) -> Polisher:
    made, _ = tiles_from(*names)
    paintings = {name: PAINTINGS[name]() for name in names}

    return Polisher(made["pixels"], sheet_of(paintings, settings_for(set(paintings), Settings()))[1])


def solid_at(polisher: Polisher, name: str) -> tuple[int, int]:
    size = polisher.size_of(name)
    x, y = size[0] // 2, size[1] // 2

    return polisher.numbers_of(name)[y * size[0] + x], y * size[0] + x


def changed(before: Image.Image, after: Image.Image) -> list[int]:
    return [at for at, (old, new) in enumerate(zip(plain(words_of(before)), plain(words_of(after)), strict=True))
            if old != new]


@pytest.mark.parametrize("names", [("pattern", "decor"), ("wall", "edges")])
def test_every_tile_pixel_is_traced_to_its_painted_one(names):
    made, _ = tiles_from(*names)
    polisher = polisher_for(*names)

    assert {name: plain(words_of(polisher.picture(name))) for name in polisher.names()} == {
        name: plain(words_of(made[name])) for name in polisher.names()}


def test_a_touched_pixel_changes_wherever_it_shows_and_nothing_else_does():
    polisher = polisher_for("pattern")
    before = {name: polisher.picture(name) for name in polisher.names()}
    numbers = polisher.numbers_of("bare-mat")
    number = numbers[16 * 512 + 40]
    polisher.touch({number: RED})

    for name in polisher.names():
        shows = [at for at, each in enumerate(polisher.numbers_of(name)) if each == number]
        assert changed(before[name], polisher.picture(name)) == shows, name

    assert number in polisher.numbers_of("bare-kit") and polisher.touched() == {number: RED}


def test_a_pixel_taken_away_moves_no_cut():
    polisher = polisher_for("pattern")
    before = polisher.picture("kit")
    row = [number for number in polisher.numbers_of("cover")[16 * 512:16 * 512 + 24] if polisher.colours[number]]
    polisher.touch({number: 0 for number in row})
    after = polisher.picture("kit")

    assert row and 0 < len(changed(before, after)) < 24 * 12
    polisher.touch({number: polisher.raw[number] for number in row})
    assert changed(before, polisher.picture("kit")) == [] and polisher.touched() == {}


# The game's own `mat` wears the grass, so a blade drawn on the grass must grow there as well.
def test_a_new_blade_of_grass_grows_on_the_dressed_tiles_too():
    polisher = polisher_for("pattern")
    cover = polisher.numbers_of("cover")
    at = next(at for at in range(512 * 15, 0, -1) if not polisher.colours[cover[at]])
    before = polisher.picture("mat")
    polisher.touch({cover[at]: RED})

    assert polisher.picture("cover").getpixel((at % 512, at // 512)) == (255, 0, 0, 255)
    assert at in changed(before, polisher.picture("mat"))


def test_what_a_cut_left_clear_can_be_drawn_on_as_well():
    polisher = polisher_for("wall", "edges")
    numbers = polisher.numbers_of("kit")
    number = next(number for number in numbers if number > polisher.trace.last)
    polisher.touch({number: RED})

    assert words_of(polisher.picture("kit"))[numbers.index(number)] == RED


def test_a_colour_drawn_on_shaded_ground_does_not_get_dark_twice():
    stone, dark, shade = (120, 90, 60), (40, 30, 20), (10, 10, 10)
    share = share_of(stone, (87, 66, 45), shade)

    assert share == pytest.approx(0.3, abs=0.01)
    assert unshaded(word_of((87, 66, 45)), share, shade, [word_of(dark), word_of(stone)]) == word_of(stone)
    assert split(unshaded(RED, share, shade, [word_of(stone)]))[0] == 255
    assert unshaded(RED, 0, shade, [word_of(stone)]) == RED and unshaded(0, share, shade, []) == 0


def test_a_solid_middle_is_found():
    polisher = polisher_for("pattern")
    number, _ = solid_at(polisher, "fill")

    assert 0 < number <= len(polisher.sheet)
    assert tiles_from_pixels(polisher.picture("pixels"), polisher.cut)["fill"].size == polisher.size_of("fill")
