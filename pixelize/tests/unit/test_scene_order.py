import pytest
from PIL import Image

from pixelize.app.api import Refused
from pixelize.own_palettes import OwnPalettes
from pixelize.scenes.edits.every import carry_out
from pixelize.scenes.edits.work import Tools, Work
from pixelize.scenes.order import layers_in_order
from pixelize.scenes.records import FACTS, GROUPS, LAYERS, NAMES, PICTURES, Scene


# Layers named by letters, from the back to the front, each at its own place.
def scene_of(names: str, places: dict[str, int] | None = None) -> Scene:
    tables = {name: {} for name in NAMES}
    tables[FACTS][0] = {"name": "Mission 1", "folder": ""}
    tables[PICTURES][1] = {"name": "Block", "look": "block", "width": 10, "height": 10}
    for i, name in enumerate(names):
        tables[LAYERS][i + 2] = {"name": name, "picture": 1, "x": (places or {}).get(name, 0), "y": 0, "group": None,
                                 "z": float(i), "is_locked": False, "is_hidden": False}

    return Scene(1, "", tables, len(names) + 2)


def after(scene: Scene, *edits: dict) -> str:
    work = Work(scene, "", Tools(lambda look, png: None, lambda look: Image.new("RGBA", (10, 10)), OwnPalettes()))
    by_name = {row["name"]: number for number, row in scene.tables[LAYERS].items()}
    carry_out(work, [{**each, **{field: numbered(each[field], by_name, scene) for field in each
                                 if field in ("layers", "in_front_of", "behind")}} for each in edits])
    scene.tables, scene.next_id = work.tables, work.next_id

    return "".join(work.tables[LAYERS][number]["name"] for number in layers_in_order(work.tables))


def numbered(value, by_name: dict[str, int], scene: Scene):
    groups = {row["name"]: number for number, row in scene.tables[GROUPS].items()}
    known = {**by_name, **groups}

    return [known[name] for name in value] if isinstance(value, list) else known[value]


def test_layers_go_to_the_front_and_the_back_in_the_order_they_had():
    assert after(scene_of("abcd"), {"do": "order", "layers": ["c", "a"], "to": "front"}) == "bdac"
    assert after(scene_of("abcd"), {"do": "order", "layers": ["d", "b"], "to": "back"}) == "bdac"


def test_a_layer_lies_in_front_of_or_behind_another():
    assert after(scene_of("abcd"), {"do": "order", "layers": ["a"], "in_front_of": "c"}) == "bcad"
    assert after(scene_of("abcd"), {"do": "order", "layers": ["d"], "behind": "b"}) == "adbc"


def test_one_step_forward_passes_the_next_one_it_touches():
    scene = scene_of("abcd", {"b": 500, "c": 5, "d": 5})

    assert after(scene, {"do": "order", "layers": ["a"], "to": "forward"}) == "bcad"
    with pytest.raises(Refused, match="Nothing it touches is behind"):
        after(scene, {"do": "order", "layers": ["b"], "to": "backward"})


def test_the_layers_of_a_group_lie_together_and_move_as_one():
    scene = scene_of("abcd")

    assert after(scene, {"do": "group", "layers": ["a", "c"], "name": "G"}) == "bacd"
    assert after(scene, {"do": "order", "layers": ["G"], "to": "back"}) == "acbd"
    assert after(scene, {"do": "order", "layers": ["d"], "in_front_of": "a"}) == "adcb"
    assert after(scene, {"do": "ungroup", "layers": ["G"]}) == "adcb"
    assert not scene.tables[GROUPS]


def test_an_empty_group_is_gone():
    scene = scene_of("ab")
    after(scene, {"do": "group", "layers": ["a"], "name": "G"})
    after(scene, {"do": "remove", "layers": ["a"]})

    assert not scene.tables[GROUPS]


def test_a_copy_lies_right_in_front_of_its_own():
    scene = scene_of("abc")
    after(scene, {"do": "group", "layers": ["a", "b"], "name": "G"})

    assert after(scene, {"do": "copy", "layers": ["a"]}) == "aabc"
    assert after(scene, {"do": "copy", "layers": ["G"], "by": [5, 0]}) == "aabaabc"


def test_the_place_between_two_never_runs_out():
    scene = scene_of("abcd")
    for _ in range(60):
        after(scene, {"do": "order", "layers": ["d"], "in_front_of": "a"})
        order = after(scene, {"do": "order", "layers": ["c"], "in_front_of": "a"})

    assert order == "acdb"
