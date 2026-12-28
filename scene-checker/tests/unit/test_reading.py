import json

import pytest
from scenes import ground_picture, shot, stone, write_scan

from scene_checker.boxes import Box
from scene_checker.reading import BadScan, read_scan


def changed(folder, **more):
    entry = json.loads((folder / "scan.json").read_text())
    (folder / "scan.json").write_text(json.dumps({**entry, **more}))

    return folder


@pytest.fixture
def folder(tmp_path):
    return write_scan(tmp_path / "scan", [shot("plain.png", stone())])


def test_what_the_game_does_not_say_is_none_and_not_empty(folder):
    scan = read_scan(folder)

    assert (scan.ground, scan.walk, scan.water, scan.things, scan.pictures) == (None,) * 5


@pytest.mark.parametrize("walk", [[[0, 5], [9, 5]], [[[0, 5], [9, 5]]]])
def test_a_walk_can_be_one_line_or_many(folder, walk):
    assert read_scan(changed(folder, walk=walk)).walk == [[(0, 5), (9, 5)]]


@pytest.mark.parametrize(("more", "said"), [
    ({"version": 2}, "version 2"),
    ({"shots": [{"file": "../secret.png"}]}, "not in the scan folder"),
    ({"shots": [{"file": "none.png"}]}, "not in the scan folder"),
    ({"zones": [{"id": "0"}]}, "not whole"),
    ({"ground": [{"x": 1}]}, "not whole"),
])
def test_a_broken_scan_is_told_in_plain_words(folder, more, said):
    with pytest.raises(BadScan, match=said):
        read_scan(changed(folder, **more))


def test_a_folder_with_no_scan(tmp_path):
    with pytest.raises(BadScan, match="no scan.json"):
        read_scan(tmp_path)


def test_a_picture_of_another_size_than_the_game_says(tmp_path):
    with pytest.raises(BadScan, match="384x216"):
        read_scan(write_scan(tmp_path / "scan", [shot("plain.png", stone(), width=100)]))


def test_the_best_picture_of_each_zone_is_used(tmp_path):
    shots = [shot("full.png", stone(), "full"), shot("ground.png", ground_picture(), "ground")]
    scan = read_scan(write_scan(tmp_path / "scan", shots))

    assert [one.kind for one in scan.best_shots("plain", "full")] == ["full"]
    assert scan.best_shots("plain") == []


def test_a_place_belongs_to_the_nearest_zone(scan_of):
    zones = [{"id": "a", "name": "A", "left": 0, "right": 100, "top": 0, "bottom": 216},
             {"id": "b", "name": "B", "left": 200, "right": 384, "top": 0, "bottom": 216}]
    scan = scan_of(shot("plain.png", stone(), zone="a"), zones=zones)

    assert [scan.zone_at(Box(x, 50, 2, 2)) for x in (20, 120, 180, 300)] == ["a", "a", "b", "b"]
