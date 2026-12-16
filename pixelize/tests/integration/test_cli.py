from unittest.mock import patch

import pytest
from PIL import Image

from pixelize.cli import main, parser


def run(*arguments: str) -> None:
    with patch("sys.argv", ["pixelize", *arguments]):
        main()


def test_it_writes_the_pixel_art_and_a_bigger_copy_next_to_each_picture(tmp_path, character, capsys):
    picture = tmp_path / "hero.png"
    character.resize((512, 512), Image.NEAREST).save(picture)

    run(str(picture), "--colours", "12", "--scale", "4")

    assert Image.open(tmp_path / "hero-pixel.png").size == (32, 32)
    assert Image.open(tmp_path / "hero-pixel-x4.png").size == (128, 128)
    assert "hero.png: 32x32 pixels" in capsys.readouterr().out


def test_many_pictures_go_into_one_folder(tmp_path, character):
    for name in ("one", "two"):
        character.resize((256, 256), Image.NEAREST).save(tmp_path / f"{name}.png")

    run(str(tmp_path / "one.png"), str(tmp_path / "two.png"), "--out", str(tmp_path / "pixel"))

    assert sorted(path.name for path in (tmp_path / "pixel").iterdir()) == ["one-pixel.png", "two-pixel.png"]


def test_it_turns_down_a_colour_count_it_cannot_keep():
    with pytest.raises(SystemExit):
        parser().parse_args(["hero.png", "--colours", "300"])


def test_it_says_when_a_picture_is_missing(tmp_path):
    with pytest.raises(SystemExit, match="not found"):
        run(str(tmp_path / "gone.png"))


def test_it_says_when_a_file_is_not_a_picture(tmp_path):
    notes = tmp_path / "notes.png"
    notes.write_text("not a picture")

    with pytest.raises(SystemExit, match="is not a picture"):
        run(str(notes))
