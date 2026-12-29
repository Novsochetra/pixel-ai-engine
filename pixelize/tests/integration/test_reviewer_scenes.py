import pytest
from claude_api import GOOD, message
from scenes_page import BLUE, PAGE, RED, added, ask, edit, seen
from window import call, text_of

pytest.importorskip("anthropic")
pytest.importorskip("pixelize.reviewer.page")


@pytest.fixture
def level(editor):
    ask(editor.address, "new", PAGE, name="Mission 1", width=400, height=100, frame_width=200, frame_height=100)

    return edit(editor.address, added("Wall", BLUE, [100, 0], [0, 0]), added("Hero", RED, [105, 5], guide=True))


def notes(editor) -> list[dict]:
    return edit(editor.address, {"do": "canvas", "name": "Mission 1"})["notes"]


def test_what_the_reviewer_finds_becomes_notes_in_the_scene(claude, editor, level):
    result = call(editor, "review_scene", scene=1, area=[100, 0, 199, 99], agent="Trees")

    # The area goes out 14 times bigger, and lies 100 to the right.
    assert "1. [107, 14, 114, 21] The edge is soft. Fix: Draw one dark pixel." in text_of(result), text_of(result)
    assert "About 6.4 cents" in text_of(result) and len(result["content"]) == 2
    [note] = notes(editor)
    assert note["is_review"] and note["box"] == [107, 14, 114, 21] and note["fix"] == "Draw one dark pixel."


def test_a_new_review_takes_the_place_of_the_open_notes_of_the_last(claude, editor, level):
    edit(editor.address, {"do": "note", "words": "Too dark", "box": [110, 10, 120, 20]})
    call(editor, "review_scene", scene=1, area=[100, 0, 199, 99], agent="Trees")
    call(editor, "review_scene", scene=1, area=[0, 0, 99, 99], agent="Trees")
    assert len(notes(editor)) == 3

    claude.reply = message({**GOOD, "places": []})
    assert "nothing to fix" in text_of(call(editor, "review_scene", scene=1, area=[100, 0, 199, 99], agent="Trees"))
    assert [(note["words"], note["box"][0]) for note in notes(editor)] == [("Too dark", 110), ("The edge is soft.", 7)]


def test_the_reviewer_hears_that_it_is_a_scene_and_sees_no_guide(claude, editor, level):
    call(editor, "review_scene", scene=1, agent="Trees")
    told = claude.asked[0][1]["messages"][0]["content"][-1]["text"]

    assert "Mission 1" in told and "200 x 100 pixels" in told and "things that float" in told
    assert seen(editor.address, "100,0,120,20", guides=0).getpixel((6, 6)) == BLUE


def test_an_agent_cannot_pass_its_own_words_off_as_a_review(editor, level):
    told = call(editor, "change_scene", scene=1, agent="Trees", edits=[
        {"do": "review", "box": [0, 0, 9, 9], "places": [{"words": "Mine", "box": [0, 0, 1, 1]}]}])

    assert told["isError"] and notes(editor) == []
