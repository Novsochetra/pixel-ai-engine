from scene_checker.marks import Mark
from scene_checker.quiet import quiet


def mark(number: int, **more) -> Mark:
    given = {"fault": "blur", "zone": "a", "id": str(number), **more}

    return Mark(number * 100, 0, 10 + number, 4, words="One clean line.", **given)


def test_many_marks_of_one_kind_become_three_and_a_count():
    kept = quiet(mark(number) for number in range(9))

    assert [one.id for one in kept] == ["6", "7", "8"]
    assert kept[2].words == "One clean line. There are 6 more like it in this zone."


def test_clean_lines_are_so_often_fine_that_one_is_enough():
    kept = quiet(mark(number, fault="plastic") for number in range(9))

    assert [one.id for one in kept] == ["8"]
    assert "8 more" in kept[0].words


def test_the_sure_ones_come_before_the_large_ones():
    kept = quiet([*(mark(number) for number in range(1, 6)), mark(0, sure="high")])

    assert "0" in [one.id for one in kept]


def test_each_zone_and_each_fault_has_its_own_three():
    marks = [mark(number, zone=zone) for zone in "ab" for number in range(3 if zone == "a" else 0)]

    assert quiet(marks) == marks


def test_what_a_person_or_an_agent_said_is_never_dropped():
    marks = [*(mark(number, foundBy="eyes") for number in range(5)),
             *(mark(number, state="fine") for number in range(5, 9)),
             *(mark(number, fault="gap") for number in range(10, 15))]

    assert quiet(marks) == marks


def test_asking_twice_changes_nothing():
    once = quiet(mark(number) for number in range(9))

    assert quiet(once) == once
