from collections.abc import Iterable
from dataclasses import replace

from scene_checker.book.fitting import colour_shares, likeness
from scene_checker.boxes import shared_area
from scene_checker.checks.art import at_own_size
from scene_checker.marks import Mark
from scene_checker.pictures import cut, shot_over
from scene_checker.scan import Scan

# One agent calls a copied thing a repeat, the next one calls it plastic.
OF_ONE_LOOK = ("plastic", "repeat")
# On a real mission the same thing had 0.79 or more in common, and two things had 0.40 or less.
SAME_LOOK = 0.7
MOST_PLACES = 4
MORE = " The same in {count} more {places} of this zone (x {at})."
Shares = list[float]


def is_one_look(mark: Mark) -> bool:
    return mark.foundBy == "eyes" and mark.fault in OF_ONE_LOOK


def shares_of(scan: Scan, mark: Mark) -> Shares | None:
    shot = shot_over(scan, mark.box, mark.zone, ("full", "plain"))

    return colour_shares(at_own_size(cut(shot, mark.box))[0]) if shot else None


def looks_alike(scan: Scan, marks: Iterable[Mark]) -> list[list[Mark]]:
    groups: list[tuple[str, Shares, list[Mark]]] = []
    for mark in marks:
        shares = shares_of(scan, mark)
        if shares is None:
            continue

        group = next((members for zone, first, members in groups
                      if zone == mark.zone and likeness(first, shares) >= SAME_LOOK), None)
        if group is None:
            groups.append((mark.zone, shares, [mark]))
        else:
            group.append(mark)

    return [members for _, _, members in groups]


def with_places(lead: Mark, rest: list[Mark]) -> Mark:
    apart: list[Mark] = []
    for mark in rest:
        if not any(shared_area(mark.box, other.box) for other in [lead, *apart]):
            apart.append(mark)

    if not apart or lead.state != "open":
        return lead

    starts = sorted(mark.x for mark in apart)
    at = ", ".join(map(str, starts[:MOST_PLACES])) + (", ..." if len(starts) > MOST_PLACES else "")

    return replace(lead, words=lead.words + MORE.format(count=len(apart), at=at,
                                                        places="place" if len(apart) == 1 else "places"))


# What the user said of one of them holds for all, so an answered mark leads its group.
def one_for_each(scan: Scan, marks: Iterable[Mark]) -> list[Mark]:
    marks = list(marks)
    first, dropped = {}, set()
    for group in looks_alike(scan, filter(is_one_look, marks)):
        group.sort(key=lambda mark: (mark.state == "open", mark.sure != "high", -mark.width * mark.height))
        lead, *rest = group
        first[lead.id] = with_places(lead, [mark for mark in rest if mark.state == "open"])
        dropped.update(mark.id for mark in rest if mark.state == "open")

    return [first.get(mark.id, mark) for mark in marks if mark.id not in dropped]
