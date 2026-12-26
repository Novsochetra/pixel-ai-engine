import base64
import json
from unittest.mock import patch

import pytest
from PIL import Image
from web import fetch, picture_png

from pixelize import Options, cli, pixelize, show, show_cli


def agents_at(address: str) -> list[dict]:
    return json.loads(fetch(address + "/api/agents")[1])["agents"]


def report(address: str, headers: dict | None = None, **given) -> tuple[int, bytes]:
    return fetch(address + "/api/agents/report", json.dumps(given).encode(), headers)


def run(command, *arguments: str) -> None:
    with patch("sys.argv", ["pixelize", *arguments]):
        command.main()


@pytest.fixture
def agent(address, monkeypatch) -> str:
    monkeypatch.setenv("PIXELIZE_AGENT", "Temple tiles")
    monkeypatch.setenv("PIXELIZE_PORT", address.rsplit(":", 1)[1])

    return address


def test_a_report_shows_with_its_picture(address):
    png = picture_png()
    assert report(address, agent="Tiles", art="Wall", png=base64.b64encode(png).decode())[0] == 200

    [card] = agents_at(address)
    assert card["name"] == "Tiles" and card["arts"][0]["width"] == 512
    assert fetch(f"{address}/api/agents/picture?art={card['arts'][0]['id']}") == (200, png)
    assert fetch(f"{address}/api/agents/picture?art=nine")[0] == 404


@pytest.mark.parametrize("given", [
    {"agent": "Tiles"},
    {"agent": " ", "art": "Wall"},
    {"agent": "Tiles", "art": "Wall", "state": "asleep"},
    {"agent": "Tiles", "art": "Wall", "png": "not a picture"},
    {"agent": "Tiles", "art": "Wall", "png": base64.b64encode(b"GIF89a").decode()},
    {"agent": "Tiles", "art": "Wall", "png": 5},
])
def test_a_report_that_makes_no_sense_is_refused(address, given):
    assert report(address, **given)[0] == 400
    assert agents_at(address) == []


def test_another_website_can_neither_see_agents_nor_report(address):
    for headers in ({"Origin": "https://example.com"}, {"Host": "example.com"}):
        assert report(address, headers, agent="Tiles", art="Wall")[0] == 403
        assert fetch(address + "/api/agents", headers=headers)[0] == 403


def test_a_locked_server_has_no_agents(locked):
    login = {"Authorization": "Basic " + base64.b64encode(b"me:pixel art").decode()}

    assert fetch(locked + "/api/agents", headers=login)[0] == 404
    assert report(locked, login, agent="Tiles", art="Wall")[0] == 404


def test_the_command_shows_each_picture_it_makes(agent, tmp_path, character):
    for name in ("wall", "floor"):
        character.resize((256, 256), Image.NEAREST).save(tmp_path / f"{name}.png")

    run(cli, str(tmp_path / "wall.png"), str(tmp_path / "floor.png"))

    [card] = agents_at(agent)
    assert card["name"] == "Temple tiles"
    assert [(art["name"], art["state"], art["width"], art["drawn"]) for art in card["arts"]] == [
        ("wall", "done", 32, 2), ("floor", "done", 32, 2)]


def test_a_script_shows_its_art_and_where_it_got_stuck(agent, character):
    pixelize(character, name="Boss")
    show(character, "Raider", "waiting", "Pick a colour")
    with pytest.raises(ZeroDivisionError):
        pixelize(Image.new("RGB", (0, 0)), Options(width=8), "Broken")

    assert [(art["name"], art["state"]) for art in agents_at(agent)[0]["arts"]] == [
        ("Boss", "done"), ("Raider", "waiting"), ("Broken", "stuck")]


def test_a_person_does_not_show(address, monkeypatch, character):
    monkeypatch.setenv("PIXELIZE_PORT", address.rsplit(":", 1)[1])

    pixelize(character, name="Boss")

    assert agents_at(address) == []


def test_any_picture_can_be_shown_from_a_shell(agent, tmp_path, character, capsys):
    character.save(tmp_path / "boss.png")

    run(show_cli, str(tmp_path / "boss.png"), "--agent", "Bosses", "--state", "stuck", "--note", "No feet")

    [card] = agents_at(agent)
    assert card["name"] == "Bosses" and card["arts"][0]["note"] == "No feet"
    assert "Shown: Bosses, boss, stuck." in capsys.readouterr().out


def test_the_shell_command_says_when_nothing_shows_it(monkeypatch, capsys):
    monkeypatch.setenv("PIXELIZE_PORT", "9")

    run(show_cli, "--art", "Boss")
    assert "shows this when it starts" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        run(show_cli)
