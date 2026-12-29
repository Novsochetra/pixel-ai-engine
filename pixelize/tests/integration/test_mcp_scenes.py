import json

import pytest
from PIL import Image
from scenes_page import BLUE, GREEN, RED, block, edit
from window import call, text_of

AGENT = {"agent": "Trees"}


@pytest.fixture
def files(tmp_path):
    for name, picture in {"wall": block(BLUE, (30, 20)), "tree": block(RED)}.items():
        picture.save(tmp_path / f"{name}.png")

    return tmp_path


@pytest.fixture
def made(editor, files):
    call(editor, "new_scene", name="Mission 1", folder="Temple", width=200, height=80, **AGENT)

    return call(editor, "change_scene", scene=1, edits=[
        {"do": "add", "path": str(files / "wall.png"), "places": [[0, 60], [30, 60]]},
        {"do": "add", "path": str(files / "tree.png"), "places": [[10, 40]], "name": "Old tree"}], **AGENT)


def test_an_agent_lays_art_and_sees_the_part_it_changed(editor, made):
    assert not made.get("isError"), text_of(made)
    assert "Done. New: " in text_of(made) and "Old tree: 10x20 at 10,40 to 19,59" in text_of(made)
    assert "(on 2 layers)" in text_of(made) and len(made["content"]) == 2
    assert "Scene 1, Mission 1 in Temple, by Trees, 3 layers." in text_of(call(editor, "list_scenes"))


def test_a_piece_is_cut_out_of_a_sheet(editor, made, files):
    sheet = block(RED, (20, 20))
    sheet.paste(GREEN, (10, 0, 20, 20))
    sheet.save(files / "sheet.png")

    told = text_of(call(editor, "change_scene", scene=1, edits=[
        {"do": "add", "path": str(files / "sheet.png"), "cut": [10, 0, 19, 19], "places": [[100, 0]]}], **AGENT))

    assert "sheet: 10x20 at 100,0" in told


def test_a_wide_scene_is_seen_in_parts_and_a_very_wide_one_small(editor, made):
    edit(editor.address, {"do": "canvas", "width": 3000})
    parts = call(editor, "look_at_scene", scene=1)
    assert len(parts["content"]) > 2 and "times smaller" not in text_of(parts)

    edit(editor.address, {"do": "canvas", "width": 40_000})
    small = call(editor, "look_at_scene", scene=1)
    assert len(small["content"]) == 2 and "times smaller" in text_of(small)


def test_an_agent_reads_what_the_user_found_wrong(editor, made):
    edit(editor.address, {"do": "note", "words": "It floats", "box": [10, 40, 20, 60]})
    told = text_of(call(editor, "look_at_scene", scene=1, area=[0, 0, 60, 79]))
    assert "Note of the user, number" in told and "It floats" in told

    number = int(told.split("Note of the user, number ")[1].split(",")[0])
    done = {"do": "answer_note", "note": number, "answer": "Put it down"}
    call(editor, "change_scene", scene=1, edits=[done], **AGENT)
    assert "It floats" not in text_of(call(editor, "look_at_scene", scene=1))
    assert call(editor, "change_scene", scene=1, edits=[{"do": "remove_note", "note": number}], **AGENT)["isError"]


def test_an_agent_takes_its_own_step_back(editor, made):
    assert "No layer shows it" in text_of(call(editor, "undo_scene", scene=1, **AGENT))
    assert "Old tree" in text_of(call(editor, "undo_scene", scene=1, redo=True, **AGENT))
    assert call(editor, "undo_scene", scene=1, agent="Another")["isError"]


def test_an_agent_makes_a_painting_pixel_art(editor, made, files):
    painting = Image.linear_gradient("L").resize((90, 60)).convert("RGB")
    painting.putdata([(x % 256, x // 90 * 4, 90) for x in range(90 * 60)])
    painting.save(files / "painting.png")
    add = {"do": "add", "path": str(files / "painting.png"), "places": [[100, 0]]}
    told = text_of(call(editor, "change_scene", scene=1, edits=[add], **AGENT))
    assert "this is no pixel art yet" in told

    picture = int(told.split("picture ")[1].split(",")[0].split(".")[0])
    fixed = {"do": "pixelize", "picture": picture, "width": 45, "colours": 16}
    told = text_of(call(editor, "change_scene", scene=1, edits=[fixed], **AGENT))
    assert "painting: 45x30" in told and "no pixel art" not in told


def test_the_scene_is_written_for_the_game_but_never_over_files(editor, made, tmp_path):
    folder = tmp_path / "out"
    assert "Wrote 4 files" in text_of(call(editor, "export_scene", scene=1, folder=str(folder)))
    assert [layer["file"] for layer in json.loads((folder / "scene.json").read_text())["layers"]] == [
        "pictures/wall.png", "pictures/wall.png", "pictures/old-tree.png"]
    assert "already has" in text_of(call(editor, "export_scene", scene=1, folder=str(folder)))


def test_a_layers_picture_opens_in_the_editor(editor, made, window):
    scene = edit(editor.address, {"do": "canvas", "width": 300})
    tree = next(layer for layer in scene["layers"] if layer["name"] == "Old tree")
    told = call(editor, "open_scene_picture", scene=1, layer=tree["id"])

    assert "shows on 1 layer of the scene" in text_of(told)
    assert (window.commands[-1]["do"], window.commands[-1]["part"]) == ("scene", tree["picture"])


def test_wrong_calls_say_what_is_wrong(editor, made):
    for tool, given in {"look_at_scene": {"scene": 9}, "open_scene_picture": {"scene": 1, "layer": 99},
                        "change_scene": {"scene": 1, "edits": [{"do": "add", "path": "/no.png", "places": [[0, 0]]}]},
                        "remove_scene": {"scene": 1, "agent": "Another"}}.items():
        assert call(editor, tool, **given)["isError"], tool

    assert not call(editor, "remove_scene", scene=1, **AGENT).get("isError")


def test_an_agent_sees_a_picture_it_painted_and_took_back(editor, made, files):
    block(GREEN).save(files / "green.png")
    tree = next(layer for layer in edit(editor.address, {"do": "canvas", "name": "M"})["layers"]
                if layer["name"] == "Old tree")
    paint = {"do": "paint", "picture": tree["picture"], "path": str(files / "green.png")}

    for told in (call(editor, "change_scene", scene=1, edits=[paint], **AGENT),
                 call(editor, "undo_scene", scene=1, **AGENT)):
        assert "Old tree: 10x20 at 10,40" in text_of(told) and len(told["content"]) == 2
