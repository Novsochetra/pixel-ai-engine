import json
from concurrent.futures import ThreadPoolExecutor

from scenes_page import BLUE, GREEN, PAGE, RED, added, ask, block, edit, layer_of, names_of, png, seen
from web import fetch


def test_a_layer_added_later_lies_in_front(address, scene):
    assert names_of(scene) == ["Wall", "Tree"]
    assert seen(address).getpixel((6, 6)) == RED

    edit(address, {"do": "order", "layers": [layer_of(scene, "Wall")["id"]], "to": "front"})

    assert seen(address).getpixel((6, 6)) == BLUE


def test_two_who_work_at_the_same_time_keep_each_others_work(address, scene):
    wall, tree = (layer_of(scene, name)["id"] for name in ("Wall", "Tree"))

    def push(given: tuple[int, str]) -> None:
        edit(address, {"do": "move", "layers": [given[0]], "by": [1, 0]}, agent=given[1])

    with ThreadPoolExecutor(8) as pool:
        list(pool.map(push, [(wall, "Walls"), (tree, "Trees")] * 20))

    now = json.loads(fetch(address + "/api/scenes/one?scene=1")[1])
    assert (layer_of(now, "Wall")["x"], layer_of(now, "Tree")["x"]) == (20, 25)


def test_everybody_takes_back_their_own_steps_only(address, scene):
    wall, tree = (layer_of(scene, name)["id"] for name in ("Wall", "Tree"))
    edit(address, {"do": "move", "layers": [wall], "by": [30, 0]}, agent="Walls")
    edit(address, {"do": "move", "layers": [tree], "by": [0, 9]})

    back = ask(address, "undo", agent="Walls", scene=1)[1]
    assert (layer_of(back, "Wall")["x"], layer_of(back, "Tree")["y"]) == (0, 14)
    assert ask(address, "undo", agent="Walls", scene=1)[0] == 400
    assert ask(address, "undo", agent="Walls", scene=1, of="Trees")[0] == 400

    again = ask(address, "redo", agent="Walls", scene=1)[1]
    assert layer_of(again, "Wall")["x"] == 30
    assert layer_of(ask(address, "undo", PAGE, scene=1, of="Walls")[1], "Wall")["x"] == 0


def test_undo_leaves_what_another_changed_since(address, scene):
    tree = layer_of(scene, "Tree")["id"]
    edit(address, {"do": "move", "layers": [tree], "by": [10, 0]}, agent="Trees")
    edit(address, {"do": "set", "layers": [tree], "x": 77})

    told = ask(address, "undo", agent="Trees", scene=1)[1]

    assert (layer_of(told, "Tree")["x"], told["did_change"]) == (77, False)


def test_undo_keeps_a_layer_the_user_moved_since(address, scene):
    bush = edit(address, added("Bush", GREEN, [40, 0]), agent="Trees")["made"][0]
    edit(address, {"do": "move", "layers": [bush], "by": [3, 0]})

    assert layer_of(ask(address, "undo", agent="Trees", scene=1)[1], "Bush")["x"] == 43


def test_an_agents_stroke_sent_by_the_page_is_the_agents_to_take_back(address, scene):
    paint = {"do": "paint", "picture": layer_of(scene, "Tree")["picture"], "pixels": [[0, 0, "#1ea03c"]]}
    told = ask(address, "edit", PAGE, scene=1, edits=[paint], by="Trees")[1]

    assert told["steps"]["others"] == ["Trees"] and told["last"]["agent"] == "Trees"


def test_undo_takes_back_only_ones_own_pixels_of_a_picture(address, scene):
    picture = layer_of(scene, "Tree")["picture"]
    edit(address, {"do": "paint", "picture": picture, "pixels": [[0, 0, "#1ea03c"], [1, 0, "#1ea03c"]]})
    edit(address, {"do": "paint", "picture": picture, "pixels": [[1, 0, "#1e3cc8"], [2, 0, "#1ea03c"]]}, agent="Trees")

    assert ask(address, "undo", PAGE, scene=1)[1]["did_change"]
    assert [seen(address).getpixel((x, 5)) for x in (5, 6, 7)] == [RED, BLUE, GREEN]

    ask(address, "redo", PAGE, scene=1)
    assert [seen(address).getpixel((x, 5)) for x in (5, 6, 7)] == [GREEN, BLUE, GREEN]


def test_a_mended_pixel_shows_on_every_copy_until_one_is_made_separate(address, scene):
    tree = layer_of(scene, "Tree")
    copy = edit(address, {"do": "copy", "layers": [tree["id"]], "by": [20, 0]})["made"][0]
    edit(address, {"do": "paint", "picture": tree["picture"], "pixels": [[0, 0, "#1ea03c"]]})
    assert [seen(address).getpixel((x, 5)) for x in (5, 25)] == [GREEN, GREEN]

    own = next(layer for layer in edit(address, {"do": "separate", "layers": [copy]})["layers"] if layer["id"] == copy)
    edit(address, {"do": "paint", "picture": own["picture"], "pixels": [[0, 0, "clear"]]})

    assert seen(address).getpixel((5, 5)) == GREEN and seen(address).getpixel((25, 5))[3] == 0


def test_a_swapped_picture_stands_on_the_same_foot(address, scene):
    tree = layer_of(scene, "Tree")["id"]
    big = {"do": "swap", "layers": [tree], "name": "Big tree", "png": png(block(GREEN, (20, 40)))}

    layer = layer_of(edit(address, big), "Tree")

    assert (layer["x"], layer["y"]) == (0, -15)


def test_a_locked_layer_stays_where_it_is(address, scene):
    tree = layer_of(scene, "Tree")["id"]
    edit(address, {"do": "set", "layers": [tree], "locked": True})
    for wrong in ({"do": "move", "by": [1, 1]}, {"do": "remove"}, {"do": "order", "to": "back"}, {"do": "set", "x": 3}):
        status, told = ask(address, "edit", agent="Trees", scene=1, edits=[{**wrong, "layers": [tree]}])
        assert status == 400 and "is locked" in told["detail"], wrong


def test_edits_that_belong_together_all_happen_or_none(address, scene):
    tree = layer_of(scene, "Tree")["id"]
    edits = [{"do": "move", "layers": [tree], "by": [9, 0]}, {"do": "remove", "layers": [999]}]

    status, told = ask(address, "edit", PAGE, scene=1, edits=edits)

    assert status == 400 and "Nothing was changed: edit 2" in told["detail"]
    assert layer_of(json.loads(fetch(address + "/api/scenes/one?scene=1")[1]), "Tree")["x"] == 5
