from scenes import FLOOR, block, thing

from scene_checker.checks import floating

SHORE = [block(0, FLOOR, 100, 40)]
RIVER = [{"x": 100, "y": 190, "width": 284, "height": 26}]


def test_a_pier_with_its_feet_in_the_water_does_not_float(cave):
    pier = thing("pier", (150, 136, 96, 80), "ground")

    assert floating.find(cave(ground=SHORE, water=RIVER, things=[pier])) == []


def test_a_thing_just_over_the_water_floats(cave):
    jar = thing("jar", (150, 155, 20, 32), "ground")

    assert [mark.fault for mark in floating.find(cave(ground=SHORE, water=RIVER, things=[jar]))] == ["floating"]
