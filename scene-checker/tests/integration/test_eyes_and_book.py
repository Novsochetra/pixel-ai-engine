import json

import pytest
from scenes import taken_again

from scene_checker.book.store import FIXED, pages, picture
from scene_checker.boxes import Box
from scene_checker.checking import check
from scene_checker.deciding import add_good, circle, decide, learn, remove_circle
from scene_checker.eyes.answers import add_answers
from scene_checker.eyes.package import Wanted, write_package
from scene_checker.reading import BadScan


def answer(package, marks: list[dict], looked: list[str] | None = None) -> None:
    names = list(json.loads((package / "looks.json").read_text())["looks"])
    entry = {"looked": names if looked is None else looked, "marks": marks}
    (package / "answers-1.json").write_text(json.dumps(entry))


def seen(name: str, x: int, y: int, **more) -> dict:
    return {"picture": name, "x": x, "y": y, "width": 20, "height": 20, "fault": "odd", "words": "Odd.", "sure": "low",
            **more}


@pytest.fixture
def package(folder, tmp_path):
    check(folder)
    write_package(folder, tmp_path / "package", Wanted())

    return tmp_path / "package"


def test_the_package_holds_all_an_agent_needs(folder, tmp_path):
    circle(folder, Box(100, 100, 20, 20), "The jar hangs in the air.")
    add_good(folder, Box(0, 0, 200, 150), "rough stone")
    tasks = write_package(folder, tmp_path / "package", Wanted(per_agent=4))
    words = tasks[0].read_text()

    assert [task.name for task in tasks] == [
        "task-1-places.md", "task-2-places.md", "task-1-stuff.md", "task-2-stuff.md"]
    assert "The jar hangs in the air." in words
    assert all((tmp_path / "package" / name).is_file() for name in words.split("`") if name.endswith(".png"))


def test_a_place_left_out_is_not_among_the_examples(folder, tmp_path):
    circle(folder, Box(100, 100, 20, 20), "The jar hangs in the air.")
    task = write_package(folder, tmp_path / "package", Wanted(left_out=["test-game/cave"]))[0]

    assert "The jar hangs in the air." not in task.read_text()


def test_answers_become_marks_and_double_ones_are_merged(folder, package):
    answer(package, [
        seen("0-close-01", 100, 100), seen("0-close-02", 102, 100, fault="plastic"),
        seen("0-close-05", 196, 168, fault="gap", width=12, height=24),
    ])
    report, refused = add_answers(folder, package)
    by_eyes = [mark for mark in report.marks if mark.foundBy == "eyes"]

    assert refused == []
    assert [(mark.x, mark.fault) for mark in by_eyes] == [(100, "odd")]
    assert next(mark for mark in report.marks if mark.fault == "gap").sure == "high"
    assert "eyes" in report.checked and "eyes" not in {entry["name"] for entry in report.not_checked}


def test_answers_that_make_no_sense_are_left_out_and_told(folder, package):
    answer(package, [
        seen("0-close-01", 9000, 100), seen("none", 1, 1), seen("0-close-01", 100, 100, words=" "),
        {"x": 1}, seen("0-close-01", 100, 100, fault="ugly"),
    ])
    report, refused = add_answers(folder, package)

    assert len(refused) == 4
    assert [mark.fault for mark in report.marks if mark.foundBy == "eyes"] == ["odd"]


def test_a_right_place_with_the_wrong_picture_number_still_counts(folder, package):
    answer(package, [seen("0-close-01", 300, 100)])
    report, refused = add_answers(folder, package)

    assert refused == []
    assert [mark.x for mark in report.marks if mark.foundBy == "eyes"] == [300]


def test_a_mark_is_cut_to_the_picture_that_holds_most_of_it(folder, package):
    x, y, width, _ = json.loads((package / "looks.json").read_text())["looks"]["0-close-01"]["box"]
    # One pixel in the named picture, the rest past its edge, where the next one shows it.
    answer(package, [seen("0-close-01", x + width - 1, y + 40, width=30)])
    report, _ = add_answers(folder, package)

    assert [mark.width for mark in report.marks if mark.foundBy == "eyes"] == [30]


def test_pictures_no_agent_opened_are_told(folder, package):
    answer(package, [], ["0-close-01"])
    report, _ = add_answers(folder, package)

    assert "0-close-02" in next(entry["why"] for entry in report.not_checked if entry["name"] == "eyes")


def test_eyes_marks_stay_until_the_scene_is_scanned_again(folder, package):
    answer(package, [seen("0-close-01", 100, 100)])
    add_answers(folder, package)

    assert "eyes" in {mark.foundBy for mark in check(folder).marks}
    taken_again(folder)
    assert "eyes" not in {mark.foundBy for mark in check(folder).marks}
    with pytest.raises(BadScan, match="taken again"):
        add_answers(folder, package)


def test_a_circle_goes_into_the_book_with_its_spot(folder):
    circle(folder, Box(100, 100, 20, 20), "Odd stone.")
    page = pages("bad")[0]

    assert (page.words, page.source) == ("Odd stone.", "test-game/cave/0")
    assert picture("bad", page).size == (192, 144)
    assert page.spot == (86, 62, 20, 20)


def test_a_fixed_circle_gets_its_fixed_picture_from_a_later_scan(folder):
    mine = circle(folder, Box(100, 100, 20, 20), "Odd stone.")
    decide(folder, mine.id, "fixed")
    assert picture("bad", pages("bad")[0], FIXED) is None

    decide(folder, mine.id, "open")
    taken_again(folder)
    check(folder)
    decide(folder, mine.id, "fixed")
    assert picture("bad", pages("bad")[0], FIXED) is not None


def test_a_removed_circle_leaves_the_book(folder):
    mine = circle(folder, Box(100, 100, 20, 20), "Odd stone.")
    remove_circle(folder, mine.id)

    assert pages("bad") == []
    assert mine.id not in {mark.id for mark in check(folder).marks}


def test_any_mark_can_be_learned_once(folder):
    gap = next(mark for mark in check(folder).marks if mark.fault == "gap")
    learn(folder, gap.id)
    learn(folder, gap.id)

    assert [page.fault for page in pages("bad")] == ["gap"]
