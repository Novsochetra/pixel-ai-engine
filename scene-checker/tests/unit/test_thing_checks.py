import pytest
from scenes import FLOOR, SIZE, block, ground_picture, shot, thing

from scene_checker.checks import (
    CannotCheck,
    PartlyChecked,
    apart,
    crowded,
    floating,
    sources,
)

HIGH = SIZE[1] - FLOOR


def names(marks) -> list[str]:
    return [mark.thing for mark in marks]


def test_things_that_stand_on_nothing_are_marked(cave):
    scan = cave(things=[
        thing("jar", (40, FLOOR - 30, 20, 30)),
        thing("lost jar", (80, FLOOR - 60, 20, 30)),
        thing("cup", (40, FLOOR - 42, 10, 12)),
        thing("bird", (200, 20, 10, 10), "air"),
    ])

    assert names(floating.find(scan)) == ["lost-jar"]


def test_a_thing_over_an_edge_is_marked(cave):
    scan = cave(ground=[block(0, FLOOR, 100, HIGH)], things=[thing("jar", (96, FLOOR - 30, 30, 30))])

    assert names(floating.find(scan)) == ["jar"]


def test_a_thing_on_a_thin_deck_stands_on_the_walk_line(cave):
    scan = cave(walk=[[[0, 80], [200, 80]]], things=[thing("jar", (96, 50, 30, 30))])

    assert floating.find(scan) == []


def test_things_on_walls_ceilings_and_water(cave):
    scan = cave(
        ground=[block(0, 0, 384, 20), block(0, 0, 20, 216)], water=[{"x": 100, "y": 180, "width": 200, "height": 36}],
        things=[
            thing("lamp", (100, 20, 10, 30), "hangs"), thing("lost lamp", (140, 60, 10, 30), "hangs"),
            thing("shield", (18, 80, 20, 20), "wall"), thing("lost shield", (200, 80, 20, 20), "wall"),
            thing("boat", (120, 170, 40, 20), "water"), thing("lost boat", (330, 120, 40, 20), "water"),
        ],
    )

    assert names(floating.find(scan)) == ["lost-lamp", "lost-shield", "lost-boat"]


def test_a_thing_the_game_says_nothing_of_is_told_not_marked(cave):
    with pytest.raises(PartlyChecked) as partly:
        floating.find(cave(things=[thing("vine", (50, 140, 10, 30), None), thing("rag", (50, 40, 10, 10), None)]))

    assert partly.value.found == []
    assert "2 things" in str(partly.value)


def apart_in(scan) -> list:
    try:
        return apart.find(scan)
    except PartlyChecked as reason:
        return reason.found


def test_a_root_far_from_its_tree_belongs_to_nothing(cave):
    tree = thing("banyan tree", (20, 60, 80, 90))

    assert names(apart_in(cave(things=[tree, thing("root", (160, 150, 40, 50), "hangs")]))) == ["root"]
    assert apart_in(cave(things=[tree, thing("root", (90, 140, 40, 50), "hangs")])) == []


def test_a_name_in_common_holds_two_things_together(cave):
    kiln = thing("kiln", (100, 100, 60, 50))

    assert apart_in(cave(things=[kiln, thing("kiln smoke", (110, 40, 30, 60), "air")])) == []
    assert names(apart_in(cave(things=[kiln, thing("kiln smoke", (300, 40, 30, 60), "air")]))) == ["kiln-smoke"]


def test_too_many_things_on_one_screen(cave):
    many = [thing(f"jar {at}", (at * 8, FLOOR - 20, 20, 20)) for at in range(45)]
    far = [{**one, "layer": "far"} for one in many]

    marks = crowded.find(cave(things=many))

    assert [mark.fault for mark in marks] == ["mess"]
    assert "45" in marks[0].words
    assert crowded.find(cave(things=many[:8])) == [] == crowded.find(cave(things=far))


def test_pictures_with_nothing_on_record(cave):
    jar = {**thing("jar", (40, 120, 20, 30)), "picture": "jar.png"}
    pictures = [
        {"name": "jar.png", "file": "jar.png", "painting": None, "pixelized": True},
        {"name": "tree.png", "file": "tree.png", "painting": "tree", "pixelized": True},
    ]

    marks = sources.find(cave(things=[jar, {**jar, "id": "jar-2"}], pictures=pictures))

    assert [mark.words for mark in marks] == ["The picture jar.png has no painting on record. It is used 2 times."]


def test_a_picture_with_no_known_place_is_told_not_marked(cave):
    with pytest.raises(PartlyChecked, match="ground.png"):
        sources.find(cave(things=[], pictures=[{"name": "ground.png", "file": "g.png", "painting": "g-1.png",
                                                "pixelized": None}]))


def test_a_game_that_keeps_no_record_gets_one_sentence_not_many_marks(cave):
    unknown = [{"name": f"{at}.png", "file": f"{at}.png", "painting": None, "pixelized": None} for at in range(300)]

    with pytest.raises(CannotCheck, match="300 pictures"):
        sources.find(cave(things=[], pictures=unknown))


def test_a_screen_is_held_against_the_others(scan_of):
    pictures = [shot(f"{at}.png", ground_picture(), x=at * SIZE[0]) for at in range(4)]
    few = [thing(f"jar {at}", (at * 96, FLOOR - 20, 20, 20)) for at in range(16)]
    extra = [thing(f"cup {at}", (SIZE[0] + at * 10, FLOOR - 40, 16, 16)) for at in range(30)]
    marks = crowded.find(scan_of(*pictures, things=[*few, *extra]))

    assert len(marks) == 1
    assert "The other screens have about 6" in marks[0].words


def test_a_short_root_in_a_bank_is_no_fault(cave):
    assert apart_in(cave(things=[thing("roots", (100, FLOOR, 30, 30), None)])) == []


def test_it_tells_how_many_things_do_not_say_what_they_hold(cave):
    sign = thing("sign", (40, 120, 20, 30), holds="ground")
    things = [sign, thing("jar", (80, 120, 20, 30)), thing("cup", (9, 9, 9, 9))]

    with pytest.raises(PartlyChecked, match="^2 things"):
        apart.find(cave(things=things))

    assert apart.find(cave(things=things[:1])) == []


def test_many_pictures_with_no_place_are_a_count_and_three_names(cave):
    pictures = [{"name": f"p{at}", "file": "p.png", "painting": "p", "pixelized": None} for at in range(40)]

    with pytest.raises(PartlyChecked, match=r"^40 pictures .* for example p0, p1, p2\.$"):
        sources.find(cave(things=[], pictures=pictures))
