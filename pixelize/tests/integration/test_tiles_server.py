import base64
import io
import json
import zipfile

import pytest
from PIL import Image
from test_restart import address_of, running
from tile_art import decor, pattern
from tiles_page import PAGE, ask, new_set, painting, sets_at
from web import fetch

from pixelize.app.api import Refused
from pixelize.tiles import work


def test_the_files_come_in_a_zip_under_the_games_names(address):
    new_set(address, name="River Bank")
    ask(address, "decor", PAGE, set=1, add={"piece": 1, "x": 40, "y": 60})
    with zipfile.ZipFile(io.BytesIO(fetch(address + "/api/tiles/zip?set=1")[1])) as files:
        pictures = [name for name in files.namelist() if name.endswith(".png")]
        sizes = {name: Image.open(io.BytesIO(files.read(name))).size for name in pictures}
        facts = json.loads(files.read("decor-river-bank.json"))

    assert sizes["kit-river-bank.png"] == (128, 176) and sizes["mat-river-bank.png"] == (512, 96)
    assert "fill-river-bank.png" in sizes and "fringe-river-bank.png" in sizes
    assert len(facts["pieces"]) == 3 and facts["placed"][0]["x"] == 40


@pytest.mark.parametrize("given", [
    {"name": ""}, {"paintings": {}}, {"paintings": {"sky": {}}}, {"paintings": {"pattern": {"png": "no"}}},
    {"settings": {"tile": 20}}, {"settings": {"colours": 1}}, {"settings": {"glow": 1}},
    {"settings": {"shade": "red"}}])
def test_a_wrong_request_is_refused_and_leaves_no_set(address, given):
    whole = {"name": "Bank", "agent": "Tiles", "paintings": {"pattern": painting(pattern())}, **given}
    status, told = ask(address, "new", **whole)

    assert status == 400 and told["detail"] and sets_at(address) == []


def test_a_set_that_cannot_be_made_says_why(address, monkeypatch):
    def refuse(*_):
        raise Refused("The pieces are too small.")

    monkeypatch.setattr(work, "make_steps", refuse)
    status, _ = ask(address, "new", name="Bank", agent="Tiles", paintings={"pattern": painting(pattern())})

    assert status == 400
    assert (sets_at(address)[0]["state"], sets_at(address)[0]["problem"]) == ("stuck", "The pieces are too small.")


def test_no_picture_is_read_from_outside_the_sets_folder(address):
    new_set(address)

    for name in ("..%2F..%2Fsecret", "set.json", "nothing", ""):
        assert fetch(f"{address}/api/tiles/picture?set=1&name={name}")[0] == 404, name
    assert fetch(f"{address}/api/tiles/picture?set=9&name=kit")[0] == 404


def test_the_words_for_a_painter_name_the_material(address):
    words = json.loads(fetch(address + "/api/tiles/words?material=grey%20limestone&cover=dry%20leaves")[1])

    assert "grey limestone" in words["pattern"] and "dry leaves" in words["pattern"] and words["decor"]


def test_a_locked_server_has_no_tile_sets(locked):
    login = {"Authorization": "Basic " + base64.b64encode(b"me:pixel art").decode()}

    assert fetch(locked + "/api/tiles", headers=login)[0] == 404
    assert ask(locked, "new", login, name="Bank", agent="Tiles")[0] in (403, 404)


def test_the_sets_are_there_again_after_a_restart(tmp_path):
    with running(tmp_path) as server:
        new_set(address_of(server))
        ask(address_of(server), "decor", PAGE, set=1, add={"piece": 2, "x": 40, "y": 60})
        ask(address_of(server), "note", PAGE, set=1, words="here", box=[1, 2, 3, 4])
        before = sets_at(address_of(server))

    with running(tmp_path) as server:
        assert sets_at(address_of(server)) == before
        assert ask(address_of(server), "room", agent="Tiles", set=1, as_game=True)[1]["as_game"]


def test_the_agents_page_shows_the_tiles_too(address):
    new_set(address)
    agents = json.loads(fetch(address + "/api/agents")[1])["agents"]

    assert [(agent["name"], agent["arts"][0]["state"]) for agent in agents] == [("Tiles", "waiting")]


def test_a_note_can_be_about_a_picture_of_any_step(address):
    new_set(address)
    spot = {"set": 1, "words": "cut off", "box": [1, 2, 9, 9]}
    note = ask(address, "note", PAGE, **spot, step="pieces", picture="pieces")[1]["notes"][0]

    assert (note["step"], note["picture"]) == ("pieces", "pieces")
    assert ask(address, "note", PAGE, **spot)[1]["notes"][1]["step"] == "room"
    assert ask(address, "note", PAGE, **spot, step="pieces", picture="../set")[0] == 400


def test_a_mark_of_an_early_step_stays_when_the_room_changes(address):
    cut = painting(decor().crop((160, 0, 1536, 1024)))
    tiles = new_set(address, paintings={"pattern": painting(pattern()), "decor": cut})
    changed = ask(address, "room", PAGE, set=1, strokes=[{"block": "ground", "area": [0, 3, 2, 3]}])[1]

    assert "border" in {mark["check"] for mark in tiles["marks"]}
    assert [mark for mark in changed["marks"] if mark["step"] != "room"] == [
        mark for mark in tiles["marks"] if mark["step"] != "room"]
