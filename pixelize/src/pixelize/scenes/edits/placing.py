from pixelize.app.api import Refused
from pixelize.scenes.edits.work import Box, Work
from pixelize.scenes.order import group_of, lay, siblings
from pixelize.scenes.records import GROUPS

WAYS = ("front", "back", "forward", "backward")


# The place of one among the others of its group, without those that move.
def beside(work: Work, number: int, moving: list[int]) -> int:
    others = [other for other in siblings(work.tables, group_of(work.tables, number)) if other not in moving]

    return others.index(number)


def check_can_join(work: Work, numbers: list[int], group: int | None) -> None:
    if group is not None and any(number in work.tables[GROUPS] for number in numbers):
        raise Refused("A group cannot lie inside a group.")


def lay_by(work: Work, numbers: list[int], other: object, is_in_front: bool) -> None:
    if other not in work.chosen({"layers": [other]}) or other in numbers:
        raise Refused("Name another layer or group to lay it by.")

    group = group_of(work.tables, other)
    check_can_join(work, numbers, group)
    lay(work.tables, numbers, group, beside(work, other, numbers) + is_in_front)


def lie_over(one: Box, other: Box) -> bool:
    return one[0] < other[2] and other[0] < one[2] and one[1] < other[3] and other[1] < one[3]


# One step past the nearest one it lies over. In a wide scene the very next one is often far away, and passing it
# would change nothing one can see.
def step_past(work: Work, number: int, is_forward: bool) -> None:
    group = group_of(work.tables, number)
    order = siblings(work.tables, group)
    at = order.index(number)
    ahead = order[at + 1:] if is_forward else order[:at][::-1]
    passed = next((other for other in ahead if lie_over(work.box(number), work.box(other))), None)
    if passed is None:
        raise Refused(f"Nothing it touches is {'in front of' if is_forward else 'behind'} it.")

    lay(work.tables, [number], group, beside(work, passed, [number]) + is_forward)


def lay_at_end(work: Work, numbers: list[int], is_front: bool) -> None:
    groups = dict.fromkeys(group_of(work.tables, number) for number in numbers)
    for group in groups:
        own = [number for number in numbers if group_of(work.tables, number) == group]
        lay(work.tables, own, group, len(siblings(work.tables, group)) - len(own) if is_front else 0)


def lay_into(work: Work, numbers: list[int], given: dict) -> None:
    group = given["into"]
    if group is not None:
        work.row(GROUPS, group)

    check_can_join(work, numbers, group)
    others = [number for number in siblings(work.tables, group) if number not in numbers]
    lay(work.tables, numbers, group, 0 if given.get("to") == "back" else len(others))


def in_order(work: Work, numbers: list[int]) -> list[int]:
    every = [number for top in siblings(work.tables, None)
             for number in (top, *(siblings(work.tables, top) if top in work.tables[GROUPS] else []))]

    return sorted(numbers, key=every.index)


def order(work: Work, given: dict) -> None:
    numbers = in_order(work, work.chosen(given))
    work.check_free(numbers)
    work.touched.update(numbers)
    if "into" in given:
        return lay_into(work, numbers, given)

    if "in_front_of" in given or "behind" in given:
        return lay_by(work, numbers, given.get("in_front_of", given.get("behind")), "in_front_of" in given)

    way = given.get("to")
    if way not in WAYS:
        raise Refused(f"Say where to: {', '.join(WAYS)}, or in_front_of, behind or into another.")

    if way in ("front", "back"):
        return lay_at_end(work, numbers, way == "front")

    for number in reversed(numbers) if way == "forward" else numbers:
        step_past(work, number, way == "forward")
