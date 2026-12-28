from dataclasses import replace

import pytest

from scene_checker.boxes import Box
from scene_checker.marks import mark_on, named
from scene_checker.memory import remember, with_memory

SPOT = named([mark_on(Box(100, 100, 20, 20), "plastic", "It shines.", zone="0")])[0]


@pytest.fixture
def scan(scan_of):
    return scan_of()


def states(scan, *marks) -> list[str]:
    return [mark.state for mark in with_memory(scan, list(marks))]


def test_a_spot_that_is_fine_stays_fine_in_each_later_scan(scan):
    remember(scan, replace(SPOT, state="fine"))
    later = replace(scan, taken_at="2026-02-02")

    assert states(later, SPOT) == ["fine"]
    assert states(later, replace(SPOT, x=103, fault="odd")) == ["fine"]


def test_a_fine_spot_does_not_hide_the_one_beside_it(scan):
    remember(scan, replace(SPOT, state="fine"))

    assert states(scan, replace(SPOT, x=130)) == ["open"]


def test_a_whole_screen_that_is_fine_hides_no_other_fault_in_it(scan):
    remember(scan, mark_on(Box(0, 0, 384, 216), "mess", "Too much.", zone="0", id="screen", state="fine"))

    assert states(scan, SPOT) == ["open"]


def test_fixed_holds_for_this_scan_and_a_later_scan_can_find_it_again(scan):
    remember(scan, replace(SPOT, state="fixed"))

    assert states(scan, SPOT) == ["fixed"]
    assert states(replace(scan, taken_at="2026-02-02"), SPOT) == ["open"]


def test_the_users_circle_comes_back_in_the_next_scan(scan):
    circle = mark_on(Box(5, 5, 20, 20), "odd", "What is this?", foundBy="user", zone="0", id="user-1")
    remember(scan, circle)

    assert with_memory(replace(scan, taken_at="2026-02-02"), [SPOT]) == [circle, SPOT]


def test_opened_again_is_forgotten(scan):
    remember(scan, replace(SPOT, state="fine"))
    remember(scan, SPOT)

    assert states(scan, SPOT) == ["open"]
