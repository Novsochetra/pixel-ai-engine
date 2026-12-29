import io
import json
import zipfile

from PIL import Image
from scenes_page import BLUE, GREEN, PAGE, RED, added, ask, block, edit, layer_of, png, seen
from web import fetch

from pixelize.scenes.records import read_scene

CLEAR = (0, 0, 0, 0)


# A far strip of 10 pixels, red at its left end, that goes on sideways, and a post on the ground.
def far_scene(address: str) -> dict:
    ask(address, "new", PAGE, name="Zone 1", width=1000, height=216)
    strip = block(GREEN, (10, 20))
    strip.paste(RED, (0, 0, 1, 20))
    far = {"do": "add", "name": "Far", "png": png(strip), "places": [[0, 0]], "speed": 0.5, "repeated": True}

    return edit(address, far, added("Post", BLUE, [120, 30]))


def screen(address: str, at: int, **more) -> Image.Image:
    query = "&".join(f"{name}={value}" for name, value in {"scene": 1, "scroll": at, **more}.items())

    return Image.open(io.BytesIO(fetch(f"{address}/api/scenes/look?{query}")[1])).convert("RGBA")


def reds(picture: Image.Image) -> list[int]:
    return [x for x in range(30) if picture.getpixel((x, 5)) == RED]


def test_a_far_layer_goes_by_at_its_own_speed(address):
    far_scene(address)

    assert screen(address, 0).size == (384, 216)
    assert reds(screen(address, 0)) == [0, 10, 20]
    assert reds(screen(address, 6)) == [7, 17, 27]
    assert screen(address, 100).getpixel((20, 40)) == BLUE


def test_a_repeated_layer_fills_the_still_scene_too_but_not_beyond(address):
    far_scene(address)

    assert seen(address, "-20,0,40,20").getpixel((10, 5)) == CLEAR
    assert seen(address, "990,0,1010,20").getpixel((9, 5)) == GREEN
    assert seen(address, "990,0,1010,20").getpixel((10, 5)) == CLEAR


def test_each_zone_has_its_own_sky(address):
    far_scene(address)
    edit(address, added("Night", BLUE, [500, 0], speed=0.1, start=500, repeated=True))

    assert screen(address, 499).getpixel((300, 5)) in (RED, GREEN)
    assert screen(address, 500).getpixel((300, 5)) == BLUE
    assert seen(address, "499,0,501,1").getpixel((0, 0)) == GREEN
    assert seen(address, "499,0,501,1").getpixel((1, 0)) == BLUE


def test_a_groups_layers_take_its_speed_and_undo_brings_the_old_one_back(address):
    far = layer_of(far_scene(address), "Far")["id"]
    group = edit(address, {"do": "group", "layers": [far], "name": "Sky"})["made"][0]
    assert layer_of(edit(address, {"do": "set", "layers": [group], "speed": 0.03}), "Far")["speed"] == 0.03

    assert layer_of(ask(address, "undo", PAGE, scene=1)[1], "Far")["speed"] == 0.5


def test_a_wrong_or_locked_speed_is_refused(address):
    far = layer_of(far_scene(address), "Far")["id"]
    for wrong in ({"speed": -1}, {"speed": "fast"}, {"speed": True}, {"start": -5}, {"repeated": 1}):
        assert ask(address, "edit", PAGE, scene=1, edits=[{"do": "set", "layers": [far], **wrong}])[0] == 400

    edit(address, {"do": "set", "layers": [far], "locked": True})
    refused = ask(address, "edit", PAGE, scene=1, edits=[{"do": "set", "layers": [far], "speed": 1}])
    assert "locked" in refused[1]["detail"]


def test_the_game_gets_the_speeds(address):
    far_scene(address)
    with zipfile.ZipFile(io.BytesIO(fetch(address + "/api/scenes/zip?scene=1")[1])) as files:
        far, post = json.loads(files.read("scene.json"))["layers"]

    assert (far["speed"], far["start"], far["repeated"]) == (0.5, 0, True)
    assert (post["speed"], post["repeated"]) == (1, False)


def test_the_scene_says_how_many_colours_the_game_gets(address):
    scene = far_scene(address)
    assert scene["colours"] == 3

    assert edit(address, {"do": "set", "layers": [layer_of(scene, "Post")["id"]], "guide": True})["colours"] == 2


def test_a_scene_kept_before_there_were_speeds_moves_with_the_ground():
    layer = {"id": 2, "name": "Wall", "picture": 1, "group": None, "z": 0, "x": 0, "y": 0}
    note = {"id": 3, "words": "Floats", "box": [0, 0, 1, 1]}
    kept = {"number": 1, "agent": "", "next_id": 4, "changed": 0, "facts": [{"id": 0}], "pictures": [], "groups": [],
            "marks": [], "layers": [layer], "notes": [note]}

    tables = read_scene(kept).tables

    assert (tables["layers"][2]["speed"], tables["layers"][2]["is_repeated"]) == (1, False)
    assert tables["notes"][3]["scroll"] is None
