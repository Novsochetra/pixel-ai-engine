from scene_checker.boxes import Box, shared_area
from scene_checker.checks.reason import CannotCheck, PartlyChecked
from scene_checker.checks.support import REACH, blocks, line_boxes, others, over, spans_share, under
from scene_checker.marks import Mark, mark_on
from scene_checker.scan import Scan, Thing

# A jar half over an edge falls; a tree may reach far beyond its foot.
ENOUGH_FOOT = 0.25
WORDS = {
    "ground": "The {name} stands on nothing.",
    "wall": "The {name} should hang on a wall, but there is no wall behind it.",
    "hangs": "The {name} hangs from nothing.",
    "water": "The {name} should be in the water, but there is no water.",
}


# The legs of a pier go down to a bed under the water, which no solid block shows.
def is_foot_in_water(scan: Scan, thing: Thing) -> bool:
    foot = Box(thing.box.x, thing.box.bottom - 1, thing.box.width, 1)

    return spans_share(foot, scan.water or []) >= ENOUGH_FOOT


def is_held(scan: Scan, thing: Thing) -> bool:
    solid, near = blocks(scan), others(scan, thing)
    if thing.stands == "ground":
        stands_on = [*solid, *line_boxes(scan), *near]

        return spans_share(under(thing.box), stands_on) >= ENOUGH_FOOT or is_foot_in_water(scan, thing)

    if thing.stands == "hangs":
        return spans_share(over(thing.box), [*solid, *near]) > 0

    touched = scan.water or [] if thing.stands == "water" else [*solid, *near]

    return any(shared_area(thing.box.grown(REACH), box) for box in touched)


def find(scan: Scan) -> list[Mark]:
    if scan.things is None or not scan.ground:
        raise CannotCheck("This needs the list of things and the solid blocks.")

    near_things = [thing for thing in scan.things if thing.layer != "far" and thing.stands != "air"]
    marks = [mark_on(thing.box, "floating", WORDS[thing.stands].format(name=thing.name),
                     sure="high", thing=thing.id)
             for thing in near_things if thing.stands in WORDS and not is_held(scan, thing)]

    unknown = sum(thing.stands is None for thing in near_things)
    if unknown:
        raise PartlyChecked(f"{unknown} things do not say what they stand on.", marks)

    return marks
