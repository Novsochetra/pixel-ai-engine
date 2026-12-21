import base64
import io
import json
import threading

import pytest
from PIL import Image

from pixelize.app.api import png_url
from pixelize.app.server import serve
from pixelize.mcp.catalog import TOOLS
from pixelize.mcp.editor import Editor
from pixelize.mcp.server import reply_to
from pixelize.mcp.tools import HANDLERS

RED = (200, 30, 30, 255)


# Stands in for the editor's window: one picture, on which each draw puts one red pixel.
class Window:
    def __init__(self, relay, picture: Image.Image) -> None:
        self.relay = relay
        self.picture = picture
        self.commands = []
        relay.claim("window")
        threading.Thread(target=self.listen, daemon=True).start()

    def listen(self) -> None:
        while "window" not in self.relay.gone:
            command = self.relay.take("window", 0.2)
            if command:
                self.commands.append(command)
                self.relay.answer(command["number"], self.answer(command))

    def answer(self, command: dict) -> dict:
        if command.get("picture", 1) != 1:
            return {"error": "No open picture has that number."}

        before = self.picture.copy()
        if command["do"] == "draw":
            self.picture.putpixel((3, 4), RED)

        width, height = self.picture.size

        return {"picture": 1, "name": "hero", "width": width, "height": height,
                "png": png_url(self.picture), "before": png_url(before)}


@pytest.fixture
def server():
    server = serve(0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield server
    server.RequestHandlerClass.relay.leave("window")
    server.shutdown()


@pytest.fixture
def editor(server) -> Editor:
    return Editor(f"http://127.0.0.1:{server.server_address[1]}")


@pytest.fixture
def window(server, character) -> Window:
    return Window(server.RequestHandlerClass.relay, character.convert("RGBA"))


def request(editor: Editor, method: str, params: dict) -> dict:
    return reply_to(editor, json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}))


def call(editor: Editor, name: str, **given) -> dict:
    return request(editor, "tools/call", {"name": name, "arguments": given})["result"]


def text_of(result: dict) -> str:
    return result["content"][0]["text"]


def test_it_introduces_itself_and_lists_a_handler_for_every_tool(editor):
    hello = request(editor, "initialize", {"protocolVersion": "2025-06-18"})["result"]

    assert hello["protocolVersion"] == "2025-06-18" and "preview" in hello["instructions"]
    assert request(editor, "tools/list", {})["result"]["tools"] == TOOLS
    assert {tool["name"] for tool in TOOLS} == set(HANDLERS)


def test_a_draw_comes_back_with_what_changed_as_pictures(editor, window):
    result = call(editor, "draw", picture=1, steps=[{"do": "pixels"}])

    assert "1 pixels changed, from 3,4 to 3,4" in text_of(result)
    pictures = [Image.open(io.BytesIO(base64.b64decode(part["data"]))) for part in result["content"][1:]]
    assert len(pictures) == 2 and all(picture.format == "PNG" for picture in pictures)


def test_looking_at_an_area_reads_its_letters(editor, window):
    result = call(editor, "look", picture=1, area=[13, 9, 14, 10], letters=True)

    assert "=#28c83c" in text_of(result) and "y10: " in text_of(result)
    assert call(editor, "look", picture=1, area=[90, 90, 95, 95])["isError"]


def test_opening_sends_the_picture_and_only_the_settings_given(editor, window, character, tmp_path):
    character.save(tmp_path / "hero.png")

    call(editor, "open_picture", path=str(tmp_path / "hero.png"), colours=8, clear_background=True)

    assert window.commands[0]["settings"] == {"colours": "8", "background": "clear"}
    assert window.commands[0]["name"] == "hero.png"


def test_saving_writes_the_pixels_and_never_replaces_a_file_unasked(editor, window, tmp_path):
    target = tmp_path / "new.png"

    assert "Saved" in text_of(call(editor, "save", picture=1, path=str(target), scale=2))
    assert Image.open(target).size == (64, 64)
    assert "already there" in text_of(call(editor, "save", picture=1, path=str(target)))
    assert Image.open(target).size == (64, 64)
    assert not call(editor, "save", picture=1, path=str(target), overwrite=True).get("isError")
    assert Image.open(target).size == (32, 32)


@pytest.mark.parametrize("name, given, problem", [
    ("look", {"picture": 7}, "No open picture"),
    ("look", {}, "Also give: picture"),
    ("open_picture", {"path": "/nowhere/hero.png"}, "not found"),
    ("open_picture", {"path": "hero.png"}, "whole path"),
    ("save", {"picture": 1, "path": "/tmp/hero.jpg"}, ".png"),
    ("save", {"picture": 1, "path": "/tmp/hero.png", "scale": 1000}, "Scale"),
])
@pytest.mark.usefixtures("window")
def test_what_goes_wrong_is_said(editor, name, given, problem):
    result = call(editor, name, **given)

    assert result["isError"] and problem in text_of(result)


def test_it_says_when_the_app_or_its_window_is_not_open(editor):
    assert "No Pixelize window" in text_of(call(editor, "list_pictures"))
    assert "uv run pixelize-app" in text_of(call(Editor("http://127.0.0.1:9"), "list_pictures"))


def test_odd_messages_get_a_protocol_error_or_no_answer(editor):
    assert reply_to(editor, "{")["error"]["code"] == -32700
    assert request(editor, "tools/call", {"name": "paint"})["error"]["code"] == -32602
    assert request(editor, "resources/list", {})["error"]["code"] == -32601
    assert reply_to(editor, '{"jsonrpc": "2.0", "method": "notifications/initialized"}') is None
