from collections.abc import Iterable
from dataclasses import replace

from scene_checker.marks import Mark

# One picture used forty times gives forty marks for one fault. A person reads three, fixes that
# picture, and the next check shows what is left.
MOST_ALIKE = 3
# On three real missions nearly every clean line was a good stone edge or water.
MOST_OF = {"plastic": 1}
GUESSES = ("plastic", "repeat", "loose", "blur", "colours", "pixel-size")
MORE = " There are {count} more like it in this zone."


def is_loud(mark: Mark) -> bool:
    return mark.foundBy == "code" and mark.state == "open" and mark.fault in GUESSES


def quiet(marks: Iterable[Mark]) -> list[Mark]:
    marks = list(marks)
    alike: dict[tuple[str, str], list[Mark]] = {}
    for mark in filter(is_loud, marks):
        alike.setdefault((mark.zone, mark.fault), []).append(mark)

    first, dropped = {}, set()
    for (_, fault), group in alike.items():
        group.sort(key=lambda mark: (mark.sure != "high", -mark.width * mark.height))
        rest = group[MOST_OF.get(fault, MOST_ALIKE):]
        dropped.update(mark.id for mark in rest)
        if rest:
            first[group[0].id] = replace(group[0], words=group[0].words + MORE.format(count=len(rest)))

    return [first.get(mark.id, mark) for mark in marks if mark.id not in dropped]
