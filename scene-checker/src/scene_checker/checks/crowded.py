from statistics import median

from scene_checker.boxes import Box, around, shared_area
from scene_checker.checks.reason import CannotCheck
from scene_checker.marks import Mark, mark_on
from scene_checker.scan import Scan, Thing, Zone

# A game screen is about 16 to 9, and a side view shows its zone at full height.
WIDE = 16 / 9
# A usual screen of a rich and good scene had 24.
FEWEST = 24
# How many things are many differs from game to game, so a screen is held against the others.
MORE_THAN_USUAL = 1.5
# The fullest screen of a good scene had 38.
MOST = 40
LARGE_ENOUGH = 16
WORDS = "Too many things are on this one screen: {count}. Take some away."
UNLIKE_OTHERS = "Too many things are on this one screen: {count}. The other screens have about {usual}."


def counted(thing: Thing) -> bool:
    return thing.layer != "far" and min(thing.box.width, thing.box.height) >= LARGE_ENOUGH


def screens(zone: Zone) -> list[Box]:
    width = min(zone.box.width, round(zone.box.height * WIDE))
    lefts = [*range(zone.box.x, zone.box.right - width, max(1, width // 4)), zone.box.right - width]

    return [Box(left, zone.box.y, width, zone.box.height) for left in lefts]


# The fullest screen of a zone first, then the next one that shows none of it.
def find(scan: Scan) -> list[Mark]:
    if scan.things is None:
        raise CannotCheck("This needs the list of things.")

    things = [thing.box for thing in scan.things if counted(thing)]
    counts = {zone.id: [(sum(shared_area(box, screen) > 0 for box in things), screen) for screen in screens(zone)]
              for zone in scan.zones}
    usual = round(median(count for of_zone in counts.values() for count, _ in of_zone))
    limit = min(MOST, max(FEWEST, MORE_THAN_USUAL * usual))
    marks: list[Mark] = []
    for zone_id, of_zone in counts.items():
        for count, screen in sorted(of_zone, key=lambda pair: -pair[0]):
            if count > limit and not any(shared_area(mark.box, screen) for mark in marks):
                inside = [box for box in things if shared_area(box, screen)]
                shown = around(inside)
                left, top = max(shown.x, screen.x), max(shown.y, screen.y)
                box = Box(left, top, min(shown.right, screen.right) - left, min(shown.bottom, screen.bottom) - top)
                words = UNLIKE_OTHERS if count > MORE_THAN_USUAL * usual else WORDS
                marks.append(mark_on(box, "mess", words.format(count=count, usual=usual), zone=zone_id))

    return marks
