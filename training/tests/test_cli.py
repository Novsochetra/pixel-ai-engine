import json
from pathlib import Path
from unittest.mock import patch

import pytest
from PIL import Image

from pixel_training.cli import needs_login, parser, trained_lora


def test_a_gated_model_without_login_gets_the_login_hint():
    assert needs_login("OSError: Failed to load config from 'black-forest-labs/flux-3-image-klein'.")
    assert needs_login("401 Client Error")
    assert not needs_login("RuntimeError: MPS backend out of memory")


def test_tryout_runs_both_models_by_default():
    args = parser().parse_args(["tryout"])

    assert args.models == ["flux2-klein-4b", "flux2-klein-base-4b", "flux3-klein"]
    assert (args.seeds, args.rotate, args.export) == (2, 4, "rotation-v1-data")


def make_run(folder, task):
    (folder / "final").mkdir(parents=True)
    (folder / "run.json").write_text(json.dumps({"settings": {"task": task, "size": 256}}))


def test_a_lora_can_be_given_by_its_run_name(tmp_path):
    make_run(tmp_path / "runs" / "create-v1", "create")

    lora, settings = trained_lora(Path("create-v1"), "create", "--create-lora", tmp_path)

    assert lora == tmp_path / "runs" / "create-v1" / "final"
    assert settings["size"] == 256


def test_a_missing_lora_says_not_found_not_the_wrong_task(tmp_path):
    with pytest.raises(SystemExit, match="not found"):
        trained_lora(tmp_path / "nothing", "create", "--create-lora", tmp_path)


def test_a_lora_of_the_other_task_is_refused(tmp_path):
    make_run(tmp_path / "runs" / "rotate-v2", "rotate")

    with pytest.raises(SystemExit, match="is a rotate one"):
        trained_lora(tmp_path / "runs" / "rotate-v2", "create", "--create-lora", tmp_path)


def test_pixelize_writes_the_pixel_art_and_a_bigger_copy_next_to_each_picture(tmp_path, character, capsys):
    from pixel_training.cli import main

    picture = tmp_path / "hero.png"
    character.resize((512, 512), Image.NEAREST).save(picture)

    with patch("sys.argv", ["pixel-train", "pixelize", str(picture), "--colours", "12", "--scale", "4"]):
        main()

    assert Image.open(tmp_path / "hero-pixel.png").size == (32, 32)
    assert Image.open(tmp_path / "hero-pixel-x4.png").size == (128, 128)
    assert "hero.png: 32x32 pixels" in capsys.readouterr().out


def test_pixelize_turns_down_a_colour_count_it_cannot_keep():
    with pytest.raises(SystemExit):
        parser().parse_args(["pixelize", "hero.png", "--colours", "300"])


def test_pixelize_says_when_a_picture_is_missing(tmp_path):
    from pixel_training.cli import main

    with patch("sys.argv", ["pixel-train", "pixelize", str(tmp_path / "gone.png")]):
        with pytest.raises(SystemExit, match="not found"):
            main()
