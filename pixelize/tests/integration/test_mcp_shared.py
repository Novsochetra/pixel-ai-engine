from window import call, text_of


def test_a_session_pins_its_window_and_rejects_unknown_windows(editor, window, server):
    assert "window" in text_of(call(editor, "list_windows"))
    assert not call(editor, "select_window", window="window").get("isError")
    server.RequestHandlerClass.relay.claim("other")
    assert "hero" in text_of(call(editor, "list_pictures"))
    assert call(editor, "select_window", window="missing")["isError"]


def test_a_new_sprite_has_independent_layers(editor):
    assert not call(editor, "new_sprite", name="Icon", width=16, height=16, agent="Codex").get("isError")
    for name in ("Outline", "Light"):
        result = call(editor, "add_sprite_layer", sprite=1, name=name, agent="Claude")
        assert not result.get("isError"), text_of(result)

    from pixelize.mcp.scenes_seen import scene_of

    scene = scene_of(editor, 1)
    assert len(scene["layers"]) == 2
    assert len({layer["picture"] for layer in scene["layers"]}) == 2


def test_frame_tools_send_local_coordinates_and_versions(editor, window):
    result = call(editor, "edit_frame", picture=1, columns=2, rows=1, column=2, row=1,
                  steps=[{"do": "pixels", "colour": "#ff0000", "points": [[0, 0]]}])
    assert not result.get("isError"), text_of(result)
    command = window.commands[-1]
    assert (command["do"], command["column"], command["expectedVersion"]) == ("editFrame", 2, 7)
