import pytest
from scenes import SIZE, shot, stone

from scene_checker.book.fitting import examples_for, good_fit, known_pages
from scene_checker.book.store import Page, add_page
from scene_checker.boxes import Box, shared_area
from scene_checker.eyes.looks import close_ups, places, screens
from scene_checker.eyes.package import looks_at, tasks_for
from scene_checker.reading import BadScan

GREEN = [(40, 90 + shade * 10, 40) for shade in range(12)]


def test_close_ups_lie_over_one_another_and_reach_each_edge():
    starts = places(0, 384, 173)

    assert starts[0] == 0 and starts[-1] == 384 - 173
    assert all(after - before < 173 for before, after in zip(starts, starts[1:], strict=False))


def test_each_pixel_of_a_zone_is_in_a_close_up(scan_of):
    boxes = [look.box for look in close_ups(scan_of(), "0")]

    assert all(any(shared_area(Box(x, y, 1, 1), box) for box in boxes)
               for x in range(0, SIZE[0], 5) for y in range(0, SIZE[1], 5))


def test_close_ups_are_at_least_three_times_larger(scan_of):
    assert min(look.zoom for look in close_ups(scan_of(), "0")) >= 3


def test_two_shots_of_one_place_are_looked_at_once(scan_of):
    once = scan_of(shot("one.png", stone()))
    twice = scan_of(shot("one.png", stone()), shot("two.png", stone(), x=8))

    assert len(close_ups(twice, "0")) == len(close_ups(once, "0"))
    assert len(screens(twice, "0")) == 1


def test_no_strip_between_two_shots_is_left_out(scan_of):
    shots = [shot(f"{x}.png", stone(), x=x) for x in (0, 320, 448, 470, 700)]
    boxes = [look.box for look in close_ups(scan_of(*shots), "0")]
    seen = [any(shared_area(Box(x, y, 1, 1), box) for box in boxes)
            for x in range(0, 700 + SIZE[0], 5) for y in range(0, SIZE[1], 5)]

    assert sum(seen) / len(seen) > 0.99


def test_no_agent_is_left_with_one_picture(scan_of):
    looks = close_ups(scan_of(*(shot(f"{at}.png", stone(), x=at * SIZE[0]) for at in range(4))), "0")[:13]

    assert [len(part) for _, part in tasks_for(looks, 12)] == [6, 7, 6, 7]


def test_a_zone_that_is_not_there_is_told(scan_of):
    with pytest.raises(BadScan, match="no zone 7; the zones are 0"):
        looks_at(scan_of(), ["0", "7"])


def test_the_good_picture_has_like_colours_and_the_same_material_wins():
    add_page("good", Page("rock", "", "game/one/0", material="stone"), stone((200, 160)))
    add_page("good", Page("grass", "", "game/two/0", material="grass"), stone((200, 160), shades=GREEN))
    choices = known_pages("good", [])

    assert good_fit(stone((100, 80), seed=5), "", choices).page.id == "rock"
    assert good_fit(stone((100, 80), shades=GREEN), "", choices).page.id == "grass"


def test_a_place_under_test_is_left_out_of_the_book():
    for source in ("game/one/0", "game/one-more/0", "game/two/0"):
        add_page("bad", Page(source, "", source), stone((20, 20)))

    assert [page.source for page in known_pages("bad", ["game/one"])] == ["game/one-more/0", "game/two/0"]


def test_examples_show_each_kind_of_fault_first():
    for at, fault in enumerate(["plastic", "plastic", "plastic", "gap"]):
        shades = GREEN if fault == "gap" else None
        add_page("bad", Page(f"p{at}", "", "g/s/0", fault), stone((40, 40), **({"shades": shades} if shades else {})))

    chosen = examples_for([stone((40, 40))], known_pages("bad", []), 2)

    assert [page.fault for page in chosen] == ["plastic", "gap"]
