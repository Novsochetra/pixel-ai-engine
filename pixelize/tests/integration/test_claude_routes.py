import base64
import json

from web import fetch, picture_png


def test_another_website_can_neither_send_commands_nor_take_them(address):
    for headers in ({"Origin": "https://example.com"}, {"Host": "example.com", "Origin": "http://example.com"}):
        for action in ("command", "next?page=one", "claim?page=one"):
            assert fetch(f"{address}/api/claude/{action}", b"{}", headers)[0] == 403


def test_a_command_without_a_window_is_refused_with_the_reason(address):
    status, body = fetch(address + "/api/claude/command", b'{"do": "list"}')

    assert status == 409 and "No Pixelize window" in json.loads(body)["detail"]


def test_a_command_that_is_no_json_object_is_refused(address):
    assert fetch(address + "/api/claude/command", b"[1]")[0] == 400
    assert fetch(address + "/api/claude/answer", b"{}")[0] == 400
    assert fetch(address + "/api/claude/dance?page=one", b"{}")[0] == 400


def test_a_locked_server_works_under_its_own_name_and_takes_no_commands(locked):
    # Railway serves it as something.up.railway.app, never as this computer.
    login = {"Authorization": "Basic " + base64.b64encode(b"me:pixel art").decode(),
             "Host": "pixelize.example", "Origin": "https://pixelize.example"}

    assert fetch(locked + "/api/pixelize?width=32&colours=4", picture_png(), login)[0] == 200
    assert fetch(locked + "/api/claude/next?page=one", b"{}", login)[0] == 404
