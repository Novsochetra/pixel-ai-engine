from window import call, text_of

from pixelize.mcp.editor import Editor


def cards(server) -> list[dict]:
    return server.RequestHandlerClass.board.wait(0)["agents"]


def test_each_agent_that_draws_shows_with_its_art(server, editor, window):
    call(editor, "draw", picture=1, steps=[{"do": "pixels"}], agent="Temple tiles")
    call(editor, "look", picture=1, agent="Boss Singha")

    assert [(card["name"], card["arts"][0]["name"]) for card in cards(server)] == [
        ("Temple tiles", "hero"), ("Boss Singha", "hero")]
    assert cards(server)[0]["arts"][0]["width"] == 32


def test_a_saved_picture_is_done(server, editor, window, tmp_path):
    call(editor, "save", picture=1, path=str(tmp_path / "hero.png"), agent="Temple tiles")

    assert cards(server)[0]["arts"][0]["state"] == "done"


def test_an_agent_reports_art_made_elsewhere_and_what_it_waits_for(server, editor, character, tmp_path):
    character.save(tmp_path / "boss.png")

    call(editor, "report", art="Boss", state="waiting", note="Pick a colour", path=str(tmp_path / "boss.png"),
         agent="Me")

    assert cards(server)[0]["arts"][0] | {"changed": 0, "id": 0} == {
        "id": 0, "name": "Boss", "state": "waiting", "note": "Pick a colour", "changed": 0, "drawn": 1,
        "width": 32, "height": 32}
    assert "The state is one of" in text_of(call(editor, "report", art="Boss", state="asleep", agent="Me"))
    assert "shows this when it starts" in text_of(
        call(Editor("http://127.0.0.1:9", "Me"), "report", art="Boss", state="done"))


def test_the_window_hears_who_looks_and_draws_and_where(editor, window):
    call(editor, "look", picture=1, area=[1, 2, 3, 4], agent="Temple tiles")
    call(editor, "draw", picture=1, steps=[{"do": "pixels"}], agent="Temple tiles")
    look, draw = window.commands

    assert {"agent": "Temple tiles", "does": "looks here", "area": [1, 2, 3, 4]}.items() <= look.items()
    assert {"do": "draw", "agent": "Temple tiles"}.items() <= draw.items()
