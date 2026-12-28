import json
import sys

import pytest
from scenes import SIZE, ground_picture, shot, stone, taken_again, write_scan

from scene_checker import cli
from scene_checker.boxes import Box
from scene_checker.checking import check
from scene_checker.deciding import circle, decide


def written(folder) -> dict:
    return json.loads((folder / "marks.json").read_text())


def run(monkeypatch, *words) -> None:
    monkeypatch.setattr(sys, "argv", ["scene-checker", *map(str, words)])
    cli.main()


def test_the_command_writes_marks_the_way_the_contract_says(monkeypatch, capsys, folder):
    run(monkeypatch, "check", folder)
    report = written(folder)

    assert report["version"] == 1
    assert {mark["fault"] for mark in report["marks"]} == {"gap", "floating"}
    assert set(report["marks"][0]) == {"id", "zone", "x", "y", "width", "height", "fault", "words", "foundBy", "sure",
                                       "thing", "state"}
    assert "eyes" in {entry["name"] for entry in report["notChecked"]}
    assert "The lost jar stands on nothing." in capsys.readouterr().out


def test_a_broken_folder_ends_in_a_plain_sentence(monkeypatch, tmp_path):
    with pytest.raises(SystemExit, match="has no scan.json"):
        run(monkeypatch, "check", tmp_path)


def test_with_only_pictures_it_says_what_it_could_not_check(tmp_path):
    report = check(write_scan(tmp_path / "scan", [shot("full.png", stone(), "full")]))

    assert {entry["name"] for entry in report.not_checked} >= {"gap", "floating", "slant-cut", "walk-line", "source"}
    assert "plastic" in report.checked
    assert not set(report.checked) & {entry["name"] for entry in report.not_checked}


def test_what_the_user_said_holds_when_the_scene_is_scanned_again(folder):
    gap = next(mark for mark in check(folder).marks if mark.fault == "gap")
    decide(folder, gap.id, "fine")
    mine = circle(folder, Box(300, 100, 30, 30), "This looks odd.")

    taken_again(folder)
    states = {mark.id: mark.state for mark in check(folder).marks}

    assert states[gap.id] == "fine"
    assert states[mine.id] == "open"


def test_what_a_games_own_page_wrote_into_marks_json_is_kept(folder):
    check(folder)
    report = written(folder)
    next(mark for mark in report["marks"] if mark["fault"] == "gap")["state"] = "fine"
    (folder / "marks.json").write_text(json.dumps(report))

    assert {mark.fault: mark.state for mark in check(folder).marks} == {"gap": "fine", "floating": "open"}


def test_one_zone_alone_keeps_the_marks_of_the_others(tmp_path):
    holed = ground_picture()
    holed.paste((0, 0, 0, 0), (200, 170, 204, 190))
    zones = [{"id": name, "name": name, "left": left, "right": left + SIZE[0], "top": 0, "bottom": SIZE[1]}
             for name, left in (("a", 0), ("b", SIZE[0]))]
    shots = [shot(f"{zone['id']}.png", holed, "ground", zone=zone["id"], x=zone["left"]) for zone in zones]
    solid = [{"x": 0, "y": 150, "width": 2 * SIZE[0], "height": 66, "material": "earth"}]
    folder = write_scan(tmp_path / "scan", shots, zones=zones, ground=solid)

    everything = check(folder).marks
    again = check(folder, "b").marks

    assert {mark.zone for mark in everything if mark.fault == "gap"} == {"a", "b"}
    assert sorted(mark.id for mark in again) == sorted(mark.id for mark in everything)
