import json

import pytest
from scenes import shot, stone, taken_again, write_scan

from scene_checker.boxes import Box
from scene_checker.checking import check
from scene_checker.deciding import decide
from scene_checker.eyes.answers import add_answers
from scene_checker.eyes.package import Wanted, write_package

BATS = [(150 + shade * 6, 60 + shade * 4, 20) for shade in range(12)]
PADS = [(20, 120 + shade * 8, 40) for shade in range(12)]


# Three bunches of bats and one row of green pads in a cave of grey stone.
@pytest.fixture
def cave(tmp_path):
    picture = stone()
    for at, x in enumerate((20, 120, 300)):
        picture.paste(stone((40, 24), seed=at + 2, shades=BATS), (x, 30))

    picture.paste(stone((40, 24), seed=9, shades=PADS), (200, 150))

    return write_scan(tmp_path / "scan", [shot("full.png", picture, "full")])


def answered(folder, package, *marks: dict) -> list:
    write_package(folder, package, Wanted())
    names = list(json.loads((package / "looks.json").read_text())["looks"])
    given = [{"picture": names[-1], "y": 30, "width": 40, "height": 24, "sure": "high", "words": "All alike.", **mark}
             for mark in marks]
    (package / "answers-1.json").write_text(json.dumps({"looked": names, "marks": given}))

    return [mark for mark in add_answers(folder, package)[0].marks if mark.foundBy == "eyes"]


ALL = ({"x": 20, "fault": "repeat"}, {"x": 120, "fault": "plastic"}, {"x": 300, "fault": "repeat"},
       {"x": 200, "y": 150, "fault": "plastic"})


def test_one_thing_in_three_places_is_one_mark(cave, tmp_path):
    marks = answered(cave, tmp_path / "package", *ALL)

    assert [(mark.x, mark.words) for mark in marks] == [
        (20, "All alike. The same in 2 more places of this zone (x 120, 300)."), (200, "All alike.")]


def test_two_holes_stay_two_marks_though_they_look_alike(cave, tmp_path):
    marks = answered(cave, tmp_path / "package", {"x": 20, "fault": "gap"}, {"x": 120, "fault": "gap"})

    assert [mark.x for mark in marks] == [20, 120]


def test_checking_again_adds_no_second_count(cave, tmp_path):
    before = answered(cave, tmp_path / "package", *ALL)

    assert [mark for mark in check(cave).marks if mark.foundBy == "eyes"] == before


def test_a_thing_the_user_calls_fine_is_not_marked_in_another_place(cave, tmp_path):
    lead = answered(cave, tmp_path / "package", *ALL)[0]
    decide(cave, lead.id, "fine")
    taken_again(cave)
    marks = answered(cave, tmp_path / "again", {"x": 300, "fault": "repeat"}, *ALL)

    assert [mark.x for mark in marks if mark.state == "open"] == [200]
    assert [mark.box for mark in marks if mark.state == "fine"] == [Box(20, 30, 40, 24)]
