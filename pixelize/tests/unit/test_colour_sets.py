import pytest
from PIL import Image

from pixelize.cli import palette
from pixelize.colour_sets import few_colours, set_of
from pixelize.convert import Options, pixelize
from pixelize.home import home
from pixelize.own_palettes import FOLDER, OwnPalettes, codes_in, is_free_name
from pixelize.palettes import Colours
from pixelize.report import PORT

STONE = [(60, 40, 30), (110, 80, 60), (160, 130, 100), (210, 190, 160)]
MOSS = (40, 140, 50)


# Finished art: each colour a block of 4 x 8 pixels.
def art(*colours: tuple[int, int, int]) -> Image.Image:
    picture = Image.new("RGBA", (4 * len(colours), 8))
    for i, colour in enumerate(colours):
        picture.paste((*colour, 255), (4 * i, 0, 4 * i + 4, 8))

    return picture


def colours_of(picture: Image.Image) -> set[tuple[int, int, int]]:
    return set(few_colours(picture))


def test_a_set_holds_the_colours_of_all_pictures_from_dark_to_light():
    found = set_of([few_colours(art(*STONE[2:])), few_colours(art(*STONE[:3]))], 64)

    assert found == ("3c281e", "6e503c", "a08264", "d2bea0")


def test_the_most_alike_become_one_and_a_rare_one_stays():
    almost = [(red + 2, green, blue) for red, green, blue in STONE]
    big = art(*STONE, *almost).resize((320, 80), Image.Resampling.NEAREST)
    found = set_of([few_colours(big), few_colours(art(MOSS))], 5)

    assert len(found) == 5 and "288c32" in found


def test_a_picture_takes_only_the_sets_colours_but_may_add_what_it_has_nothing_like():
    own = set_of([few_colours(art(*STONE))], 64)
    plant = art(STONE[0], MOSS, (112, 81, 62))

    strict = pixelize(plant, Options(12, Colours("Stone", own=own))).image
    free = pixelize(plant, Options(12, Colours("Stone", own=own, free=4))).image

    assert colours_of(strict) <= set(STONE)
    assert colours_of(free) == {STONE[0], STONE[1], MOSS}


def test_a_big_set_is_used_whole_whatever_the_most_colours_are():
    many = [(i * 3, i * 2, 255 - i * 3) for i in range(80)]
    own = tuple("{:02x}{:02x}{:02x}".format(*colour) for colour in many)

    assert len(colours_of(pixelize(art(*many), Options(320, Colours("Many", 8, own))).image)) == 80


@pytest.mark.parametrize(("text", "codes"), [
    ("1d2b53\n#FF004D\n\n1d2b53\nhello", ("1d2b53", "ff004d")),
    ("GIMP Palette\nName: Two\n#\n 29  43  83\tnight\n255 0 77\n300 0 0", ("1d2b53", "ff004d")),
])
def test_it_reads_the_files_other_tools_write(text, codes):
    assert codes_in(text) == codes


def test_a_set_is_kept_as_a_file_and_no_name_leads_out_of_the_folder(tmp_path):
    own = OwnPalettes(tmp_path / "sets")
    own.save("Zone 2", ("1d2b53", "ff004d"))

    assert (own.names(), own.codes("Zone 2")) == (["Zone 2"], ("1d2b53", "ff004d"))
    (tmp_path / "secret.hex").write_text("1d2b53")
    assert own.codes("../secret") is None and own.codes("nes") is None


@pytest.mark.parametrize("name", ["Zone 1, Road (in the game)", "ភ្នំបាណន់", "a"])
def test_a_scenes_name_can_name_its_set(tmp_path, name):
    own = OwnPalettes(tmp_path)
    own.save(name, ("1d2b53",))

    assert own.names() == [name]


@pytest.mark.parametrize("name", ["", " a", ".a", "..", "a/b", "a\\b", "a:b", "a\nb", "x" * 41, "NES", "none"])
def test_a_name_that_is_no_file_or_taken_is_no_name(name):
    assert not is_free_name(name)


def test_the_command_takes_a_set_or_a_file_by_name(tmp_path):
    OwnPalettes(home(PORT) / FOLDER).save("Zone 2", ("1d2b53",))
    (tmp_path / "mine.hex").write_text("ff004d")

    assert palette("Zone 2").own == ("1d2b53",)
    assert palette(str(tmp_path / "mine.hex")).own == ("ff004d",)
    assert palette("nes").own == ()
