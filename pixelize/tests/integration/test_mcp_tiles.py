import json

import pytest
from PIL import Image
from tile_art import decor, pattern
from tiles_page import PAGE, ask, sets_at
from window import call, text_of

AGENT = {"agent": "Tile maker"}


@pytest.fixture
def made(editor, tmp_path):
    for name, picture in {"pattern": pattern(), "decor": decor()}.items():
        picture.save(tmp_path / f"{name}.png")

    paintings = {name: str(tmp_path / f"{name}.png") for name in ("pattern", "decor")}

    return call(editor, "make_tiles", name="Bank", paintings=paintings, **AGENT)


def test_an_agent_makes_a_set_and_sees_its_room(editor, made):
    assert not made.get("isError"), text_of(made)
    assert "Set 1, Bank, by Tile maker. The user has not said yes yet. 0 marks" in text_of(made)
    assert "118 columns of 16 pixels and 27 rows of 8" in text_of(made) and "Decor piece 3" in text_of(made)
    assert len(made["content"]) > 2 and "Set 1, Bank" in text_of(call(editor, "list_tile_sets"))


def test_an_agent_changes_the_room_and_lays_decor(editor, made):
    changed = call(editor, "change_tile_room", set=1, strokes=[{"block": "ground", "area": [2, 3, 4, 5]}], **AGENT)
    placed = call(editor, "place_decor", set=1, add={"piece": 1, "x": 30, "y": 50}, **AGENT)

    assert not changed.get("isError") and "Decor 1 is piece 1 at 30,50." in text_of(placed)
    assert call(editor, "change_tile_room", set=1, reset=True, agent="Another")["isError"]


def test_an_agent_reads_the_users_note_and_answers_it(editor, server, made):
    ask(f"http://127.0.0.1:{server.server_address[1]}", "note", PAGE, set=1, words="weird join", box=[10, 20, 30, 40])

    assert "The user's note 1, at [10, 20, 30, 40]: weird join" in text_of(call(editor, "look_at_tiles", set=1))
    assert "note 1, done" in text_of(call(editor, "answer_tile_note", set=1, note=1, answer="Fixed", **AGENT))


def test_an_agent_looks_at_one_step_or_one_spot(editor, made):
    assert len(call(editor, "look_at_tiles", set=1, step="tiles")["content"]) > 8
    assert len(call(editor, "look_at_tiles", set=1, area=[0, 100, 80, 160])["content"]) == 2
    assert call(editor, "look_at_tiles", set=1, area=[9000, 0, 9001, 1])["isError"]
    assert call(editor, "look_at_tiles", set=5)["isError"]


def test_the_files_are_written_but_never_over_others(editor, made, tmp_path):
    folder = tmp_path / "out"
    first = call(editor, "export_tiles", set=1, folder=str(folder))

    assert "has not said yes" in text_of(first)
    assert Image.open(folder / "kit-bank.png").size == (128, 176)
    assert len(json.loads((folder / "decor-bank.json").read_text())["pieces"]) == 3
    assert "already has" in text_of(call(editor, "export_tiles", set=1, folder=str(folder)))
    assert not call(editor, "export_tiles", set=1, folder=str(folder), overwrite=True).get("isError")


def test_the_words_for_a_painting_come_with_no_set(editor):
    words = text_of(call(editor, "tile_painting_words", material="red laterite"))

    assert "red laterite" in words and "For decor:" in words


def test_a_missing_painting_is_named(editor):
    assert "nothing.png not found" in text_of(
        call(editor, "make_tiles", name="Bank", paintings={"pattern": "/nothing.png"}, **AGENT))


def test_an_agent_opens_a_tile_picture_to_mend_its_pixels(editor, window, made):
    opened = call(editor, "open_tiles", set=1, picture="kit", **AGENT)
    command = window.commands[-1]

    assert (command["do"], command["set"], command["tile"], command["agent"]) == ("tiles", 1, "kit", "Tile maker")
    assert "each pixel changes in every tile" in text_of(opened) and "colours, most used first" in text_of(opened)
    assert call(editor, "open_tiles", set=1, agent="Another")["isError"]


def test_an_agent_reads_how_many_pixels_were_changed_by_hand(editor, server, made):
    address = f"http://127.0.0.1:{server.server_address[1]}"
    edition = sets_at(address)[0]["edition"]
    ask(address, "polish", PAGE, set=1, edition=edition, picture="kit", pixels=[[40, 20, "#ff0000"]])

    assert "1 pixels were changed by hand" in text_of(call(editor, "look_at_tiles", set=1))
