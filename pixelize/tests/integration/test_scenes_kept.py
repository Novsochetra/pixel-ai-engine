import base64
import io
import json
import zipfile

import pytest
from scenes_page import BLUE, GREEN, PAGE, RED, added, ask, edit, layer_of
from test_restart import address_of, running
from web import fetch


@pytest.mark.parametrize("wrong", [
    {}, {"do": "fly"}, {"do": "move"}, {"do": "move", "layers": [], "by": [1, 1]},
    {"do": "move", "layers": [[1]], "by": [1, 1]}, {"do": "move", "layers": [2], "by": [1.5, 0]},
    {"do": "add", "png": "no", "places": [[0, 0]]}, {"do": "add", "picture": 77, "places": [[0, 0]]},
    {"do": "canvas", "width": 0}, {"do": "canvas", "frame_shown": 1}, {"do": "mark", "name": "Zone 1"},
    {"do": "remove_mark", "mark": 4}, {"do": "paint", "picture": 1, "pixels": [[900, 0, "#ffffff"]]},
    {"do": "paint", "picture": 1, "pixels": [[0, 0, "red"]]}, {"do": "set", "layers": [2], "hidden": "yes"},
    {"do": "order", "layers": [2], "to": "moon"}, {"do": "ungroup", "layers": [2]}])
def test_a_wrong_edit_is_refused(address, scene, wrong):
    status, told = ask(address, "edit", PAGE, scene=1, edits=[wrong])

    assert status == 400 and told["detail"]


def test_only_its_maker_or_the_user_removes_a_scene(address, scene):
    ask(address, "new", name="Trial", agent="Trees")

    assert ask(address, "remove", agent="Trees", scene=1)[0] == 400
    assert ask(address, "remove", agent="Trees", scene=2)[0] == 200
    assert ask(address, "remove", PAGE, scene=1)[0] == 200
    assert json.loads(fetch(address + "/api/scenes")[1])["scenes"] == []


def test_the_files_hold_all_but_guides_and_hidden_layers(address, scene):
    edit(address, added("Hero", GREEN, [50, 0], guide=True), added("Old", GREEN, [60, 0], hidden=True),
         {"do": "mark", "name": "Zone 1", "x": 0})
    with zipfile.ZipFile(io.BytesIO(fetch(address + "/api/scenes/zip?scene=1")[1])) as files:
        names, facts = files.namelist(), json.loads(files.read("scene.json"))

    assert sorted(names) == ["pictures/tree.png", "pictures/wall.png", "scene.json", "scene.png"]
    assert [(layer["name"], layer["x"]) for layer in facts["layers"]] == [("Wall", 0), ("Tree", 5)]
    assert facts["marks"] == [{"name": "Zone 1", "x": 0}]


def test_no_picture_is_read_from_outside_the_scenes_folder(address, scene):
    for look in ("..%2Fscene", "", "nothing"):
        assert fetch(f"{address}/api/scenes/picture?scene=1&look={look}")[0] == 404, look
    assert fetch(f"{address}/api/scenes/look?scene=1&box=0,0,900000,900000")[0] == 404


def test_a_locked_server_has_no_scenes(locked):
    login = {"Authorization": "Basic " + base64.b64encode(b"me:pixel art").decode()}

    assert fetch(locked + "/api/scenes", headers=login)[0] == 404
    assert ask(locked, "new", login, name="Mission 1", agent="Trees")[0] in (403, 404)


def test_the_scenes_are_there_again_after_a_restart(tmp_path):
    with running(tmp_path) as server:
        ask(address_of(server), "new", PAGE, name="Mission 1")
        edit(address_of(server), added("Wall", BLUE, [0, 0]), added("Tree", RED, [5, 5]))
        tree = layer_of(edit(address_of(server), added("Bush", GREEN, [9, 9])), "Tree")["id"]
        before = edit(address_of(server), {"do": "group", "layers": [tree], "name": "Plants"})

    with running(tmp_path) as server:
        after = json.loads(fetch(address_of(server) + "/api/scenes/one?scene=1")[1])
        assert [after[name] for name in ("layers", "groups", "pictures")] == [
            before[name] for name in ("layers", "groups", "pictures")]
        new = edit(address_of(server), added("New", RED, [1, 1]))["made"][0]
        assert new > max(row["id"] for row in after["layers"])


def test_an_agents_work_shows_on_the_agents_page(address, scene):
    edit(address, added("Bush", GREEN, [9, 9]), agent="Trees")
    agents = json.loads(fetch(address + "/api/agents")[1])["agents"]

    assert [(agent["name"], agent["arts"][0]["name"]) for agent in agents] == [("Trees", "Scene: Mission 1")]
