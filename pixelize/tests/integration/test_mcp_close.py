from window import call, text_of


def test_an_agent_closes_a_picture_under_its_own_name(editor, window):
    result = call(editor, "close_picture", picture=1, agent="Temple tiles")

    assert text_of(result) == "Closed hero."
    assert {"do": "close", "picture": 1, "agent": "Temple tiles"}.items() <= window.commands[0].items()


def test_opening_says_which_agent_opens(editor, window, character, tmp_path):
    character.save(tmp_path / "hero.png")

    call(editor, "open_picture", path=str(tmp_path / "hero.png"), agent="Temple tiles")

    assert window.commands[0]["agent"] == "Temple tiles"


def test_the_list_says_which_pictures_the_agent_opened(editor, window):
    assert "You opened this one." in text_of(call(editor, "list_pictures", agent="Temple tiles"))
    assert "You opened this one." not in text_of(call(editor, "list_pictures", agent="Bosses"))


def test_a_save_tells_the_window_which_version_is_on_disk(editor, window, tmp_path):
    call(editor, "save", picture=1, path=str(tmp_path / "hero.png"))

    assert {"do": "saved", "picture": 1, "version": 7}.items() <= window.commands[-1].items()


def test_a_save_that_fails_leaves_the_picture_unsaved(editor, window, tmp_path):
    assert call(editor, "save", picture=1, path=str(tmp_path / "nowhere" / "hero.png"))["isError"]

    assert "saved" not in [command["do"] for command in window.commands]


def test_a_save_works_in_a_window_older_than_the_mcp(editor, window, tmp_path):
    window.unknown = {"saved"}

    assert "Saved" in text_of(call(editor, "save", picture=1, path=str(tmp_path / "hero.png")))
