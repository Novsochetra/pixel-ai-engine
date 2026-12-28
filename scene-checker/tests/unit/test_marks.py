from scene_checker.boxes import Box
from scene_checker.marks import mark_on, merged, named


def test_double_marks_become_one():
    marks = [mark_on(Box(0, 0, 20, 20), "gap", "a"), mark_on(Box(2, 2, 20, 20), "gap", "b")]

    assert [mark.words for mark in merged(marks)] == ["a"]


def test_a_spot_found_by_code_and_by_eyes_is_sure():
    marks = [mark_on(Box(0, 0, 20, 20), "gap", "a"), mark_on(Box(2, 2, 20, 20), "gap", "b", foundBy="eyes")]

    assert [mark.sure for mark in merged(marks)] == ["high"]


def test_two_faults_in_one_place_stay_two_marks():
    marks = [mark_on(Box(0, 0, 20, 20), "gap", "a"), mark_on(Box(0, 0, 20, 20), "plastic", "b")]

    assert len(merged(marks)) == 2


def test_two_agents_can_call_one_spot_by_two_names():
    marks = [mark_on(Box(0, at, 20, 20), fault, "a", foundBy="eyes") for at, fault in enumerate(("gap", "odd"))]

    assert len(merged(marks)) == 1


def test_each_mark_gets_its_own_name():
    names = [mark.id for mark in named([mark_on(Box(1, 2, 3, 4), "gap", "a"), mark_on(Box(1, 2, 9, 9), "gap", "b")])]

    assert names == ["gap-1-2", "gap-1-2b"]
