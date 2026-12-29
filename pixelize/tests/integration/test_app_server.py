import base64
import json
import re
import urllib.error
import urllib.request

import pytest
from web import fetch, picture_png

from pixelize.app.server import main


def test_it_serves_the_editor_and_its_options(address):
    status, page = fetch(address + "/")
    assert status == 200 and b"<title>Pixelize</title>" in page

    status, body = fetch(address + "/api/options")
    assert status == 200 and json.loads(body)["colours"]["max"] == 256


def test_every_file_the_page_links_is_served(address):
    _, page = fetch(address + "/")
    links = re.findall(rb'(?:href|src)="((?:css|js)/[^"]+)"', page)

    assert b"css/narrow.css" in links and b"css/touch.css" in links
    for link in links:
        status, body = fetch(f"{address}/{link.decode()}")
        assert status == 200 and body, link


def test_a_posted_picture_comes_back_pixelized(address):
    status, body = fetch(address + "/api/pixelize?width=32&colours=4", picture_png(), {"Content-Type": "image/png"})

    answer = json.loads(body)
    assert status == 200
    assert (answer["width"], answer["height"]) == (32, 32)
    assert answer["png"].startswith("data:image/png;base64,")


def test_another_website_cannot_post_to_it(address):
    status, body = fetch(address + "/api/pixelize", picture_png(), {"Origin": "https://example.com"})

    assert status == 403 and json.loads(body)["detail"] == "Only the Pixelize page can do that."


def test_it_serves_nothing_outside_the_editor(address):
    assert fetch(address + "/../api.py")[0] == 404
    assert fetch(address + "/%2e%2e/api.py")[0] == 404
    assert fetch(address + "/nothing.js")[0] == 404


def test_a_refusal_says_why(address):
    status, body = fetch(address + "/api/pixelize?palette=sepia", picture_png())

    assert status == 400 and json.loads(body)["detail"].startswith("There is no palette sepia. Pick one of: 1-bit,")


def test_a_locked_server_asks_for_its_password_before_anything(locked):
    for url, body in [("/", None), ("/js/main.js", None), ("/api/options", None), ("/api/pixelize", picture_png())]:
        status, answer = fetch(locked + url, body)
        assert status == 401 and json.loads(answer)["detail"] == "Pixelize asks for its password.", url

    request = urllib.request.Request(locked + "/")
    with pytest.raises(urllib.error.HTTPError) as refused:
        urllib.request.urlopen(request)
    assert refused.value.headers["WWW-Authenticate"].startswith('Basic realm="Pixelize"')


def test_the_password_opens_the_page_and_pixelizes(locked):
    login = {"Authorization": "Basic " + base64.b64encode(b"me:pixel art").decode()}

    status, page = fetch(locked + "/", headers=login)
    assert status == 200 and b"<title>Pixelize</title>" in page

    status, body = fetch(locked + "/api/pixelize?width=32&colours=4", picture_png(), login)
    assert status == 200 and json.loads(body)["width"] == 32


def test_the_health_check_needs_no_password(locked):
    status, body = fetch(locked + "/api/health")

    assert status == 200 and json.loads(body) == {"ok": True}


def test_it_will_not_open_to_other_computers_without_a_password(monkeypatch, capsys):
    monkeypatch.delenv("PIXELIZE_PASSWORD", raising=False)
    monkeypatch.setattr("sys.argv", ["pixelize-app", "--host", "0.0.0.0", "--no-browser"])

    with pytest.raises(SystemExit) as stopped:
        main()

    assert stopped.value.code == 2
    assert "set PIXELIZE_PASSWORD first" in capsys.readouterr().err
