import json

from scenes_page import BLUE, GREEN, PAGE, RED, added, ask, block, edit, layer_of, png, seen
from web import fetch

from pixelize.app.server import serve
from pixelize.mcp.colour_sets import list_colour_sets, make_colour_set


def post(address: str, action: str, headers: dict | None = None, **given) -> tuple[int, dict]:
    status, body = fetch(f"{address}/api/palettes/{action}", json.dumps(given).encode(), headers)

    return status, json.loads(body)


def names(address: str) -> list[str]:
    options = json.loads(fetch(address + "/api/options")[1])

    return [each["value"] for each in options["palettes"] if each.get("own")]


def test_a_set_made_from_a_scene_stands_in_every_list(address, scene):
    status, made = post(address, "new", PAGE, name="Zone 1", scene=1)

    assert (status, made["label"], sorted(made["colours"])) == (200, "Zone 1 (2)", ["#1e3cc8", "#c81e1e"])
    assert names(address) == ["Zone 1"]


def test_layers_put_on_a_set_take_its_colours_and_undo_brings_the_old_back(address, scene):
    post(address, "new", PAGE, name="Zone 1", scene=1)
    bush = edit(address, added("Bush", GREEN, [40, 0]))["made"]

    edit(address, {"do": "recolour", "layers": bush, "palette": "Zone 1"})
    assert seen(address).getpixel((41, 1)) in (RED, BLUE)

    ask(address, "undo", PAGE, scene=1)
    edit(address, {"do": "recolour", "layers": bush, "palette": "Zone 1", "free": 2})
    assert seen(address).getpixel((41, 1)) == GREEN


def test_a_painting_in_a_scene_is_made_with_the_set(address, scene):
    post(address, "new", PAGE, name="Zone 1", scene=1)
    made = edit(address, added("Bush", (190, 60, 50, 255), [40, 0]))
    picture = layer_of(made, "Bush")["picture"]

    edit(address, {"do": "pixelize", "picture": picture, "palette": "Zone 1", "width": 10})

    assert seen(address).getpixel((41, 1)) == RED


def test_a_set_is_not_replaced_by_mistake_nor_removed_by_an_agent(address, scene):
    post(address, "new", PAGE, name="Zone 1", scene=1)
    green = {"name": "Zone 1", "pngs": [png(block(GREEN))], "agent": "Trees"}

    assert post(address, "new", **green)[0] == 400
    assert post(address, "new", **green, replace=True)[1]["colours"] == ["#1ea03c"]
    assert post(address, "remove", name="Zone 1", agent="Trees")[0] == 400
    assert post(address, "remove", PAGE, name="Zone 1")[0] == 200
    assert names(address) == []


def test_wrong_wishes_are_refused(address, scene):
    for wrong in ({"name": "nes", "scene": 1}, {"name": "../up", "scene": 1}, {"name": "Zone"},
                  {"name": "Zone", "scene": 7}, {"name": "Zone", "set": 7}, {"name": "Zone", "scene": 1, "colours": 1}):
        assert post(address, "new", PAGE, **wrong)[0] == 400

    unknown = {"do": "recolour", "layers": [2], "palette": "No such"}
    assert ask(address, "edit", PAGE, scene=1, edits=[unknown])[0] == 400


def test_the_sets_are_there_after_a_restart(tmp_path):
    server = serve(0, folder=tmp_path)
    server.RequestHandlerClass.own.save("Zone 1", ("1d2b53",))
    server.server_close()

    again = serve(0, folder=tmp_path)
    assert again.RequestHandlerClass.own.names() == ["Zone 1"]
    again.server_close()


def test_a_server_with_a_password_keeps_none(locked):
    assert fetch(locked + "/api/palettes/new", b"{}")[0] in (401, 404)


def test_an_agent_makes_a_set_from_files_and_reads_it(editor, tmp_path):
    block(RED).save(tmp_path / "red.png")
    block(BLUE).save(tmp_path / "blue.png")
    paths = [str(tmp_path / "red.png"), str(tmp_path / "blue.png")]

    words, _ = make_colour_set(editor, {"name": "Two", "paths": paths})

    assert "Two: 2 colours" in words and "#c81e1e" in list_colour_sets(editor, {})[0]
