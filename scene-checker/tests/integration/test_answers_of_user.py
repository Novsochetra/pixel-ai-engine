import json
import sys

import pytest
from scenes import SIZE, shot, stone, write_scan

from scene_checker import cli
from scene_checker.book.store import pages
from scene_checker.checking import check


@pytest.fixture
def run(monkeypatch, capsys):
    def with_words(*words) -> str:
        monkeypatch.setattr(sys, "argv", ["scene-checker", *map(str, words)])
        cli.main()

        return capsys.readouterr().out

    return with_words


def marks_in(folder) -> dict:
    return {mark["id"]: mark for mark in json.loads((folder / "marks.json").read_text())["marks"]}


def test_a_games_page_can_answer_a_mark(run, folder):
    gap = next(mark for mark in check(folder).marks if mark.fault == "gap")
    told = run("state", folder, gap.id, "fine")

    assert told.count("\n") == 1
    assert json.loads(told) == marks_in(folder)[gap.id]
    assert json.loads(told)["state"] == "fine"
    assert next(mark.state for mark in check(folder).marks if mark.id == gap.id) == "fine"


def test_a_games_page_can_circle_a_spot_and_take_it_back(run, folder):
    check(folder)
    mark = json.loads(run("circle", folder, "--box", 100.4, 60, 30, 20, "--words", "This looks odd."))

    assert (mark["x"], mark["foundBy"], mark["zone"]) == (100, "user", "0")
    assert mark["id"] in marks_in(folder)
    assert [page.id for page in pages("bad")] == [mark["id"]]

    run("remove", folder, mark["id"])

    assert mark["id"] not in marks_in(folder)
    assert pages("bad") == []


def test_a_circle_in_a_ride_stays_in_the_ride(run, tmp_path):
    zones = [{"id": name, "name": name, "left": 0, "right": SIZE[0], "top": 0, "bottom": SIZE[1], "ownSpace": own}
             for name, own in (("0", False), ("ride-0", True))]
    shots = [shot("scene.png", stone(), "full"), shot("ride.png", stone(seed=2), "full", zone="ride-0")]
    folder = write_scan(tmp_path / "lift", shots, zones=zones)
    told = run("circle", folder, "--zone", "ride-0", "--box", 10, 10, 30, 30, "--words", "The rope ends in the air.")

    assert json.loads(told)["zone"] == "ride-0"
    assert pages("bad")[0].source.endswith("/ride-0")


@pytest.mark.parametrize("words", [
    ("state", "FOLDER", "no-such-mark", "fine"),
    ("circle", "FOLDER", "--box", 10, 10, 20, 20, "--words", " "),
    ("circle", "FOLDER", "--zone", "nowhere", "--box", 10, 10, 20, 20, "--words", "Odd."),
    ("remove", "FOLDER", "no-such-mark"),
    ("state", "/no/such/folder", "gap", "fine"),
])
def test_what_cannot_be_done_ends_in_a_plain_sentence(run, folder, words):
    check(folder)
    with pytest.raises(SystemExit) as stopped:
        run(*(folder if word == "FOLDER" else word for word in words))

    assert str(stopped.value).startswith("scene-checker: ")
    assert "\n" not in str(stopped.value)
