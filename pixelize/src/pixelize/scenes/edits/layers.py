from pixelize.app.api import Refused
from pixelize.scenes.edits.placing import beside
from pixelize.scenes.edits.ways import scroll_in
from pixelize.scenes.edits.work import Work, name_in, spot, whole_number, yes_or_no
from pixelize.scenes.order import lay, layers_in, layers_in_order
from pixelize.scenes.records import GROUPS, LAYERS

FLAGS = {"hidden": "is_hidden", "locked": "is_locked", "mirrored": "is_mirrored", "guide": "is_guide"}
OF_GROUPS = ("hidden", "locked")


# A guide, such as the hero, is there to judge sizes by: it is drawn here and never sent to the game.
def flags_in(given: dict) -> dict[str, bool]:
    return {field: yes_or_no(given[name], name) for name, field in FLAGS.items() if name in given}


# A group has no way of its own: its layers take it.
def set_scroll(work: Work, given: dict) -> None:
    fields = scroll_in(given)
    if fields:
        work.check_free(work.chosen(given))
        for number in work.chosen_layers(given):
            work.change(LAYERS, number, **fields)


def set_layers(work: Work, given: dict) -> None:
    set_scroll(work, given)
    numbers, flags = work.chosen(given), flags_in(given)
    fields = {**flags, **({"name": name_in(given)} if "name" in given else {})}
    places = {name: whole_number(given[name], name) for name in ("x", "y") if name in given}
    if places and (len(numbers) > 1 or numbers[0] in work.tables[GROUPS]):
        raise Refused("x and y place one layer. Use move for a group or for many.")

    if places or "is_mirrored" in flags:
        work.check_free(numbers)

    for number in numbers:
        if number in work.tables[LAYERS]:
            work.change(LAYERS, number, **fields, **places)
        elif set(flags) - {FLAGS[name] for name in OF_GROUPS}:
            raise Refused("A group can be hidden, locked and named. Give the numbers of its layers for the rest.")
        else:
            work.change(GROUPS, number, **fields)


def move(work: Work, given: dict) -> None:
    right, down = spot(given.get("by"), "by")
    work.check_free(work.chosen(given))
    for number in work.chosen_layers(given):
        row = work.tables[LAYERS][number]
        work.change(LAYERS, number, x=row["x"] + right, y=row["y"] + down)


def remove(work: Work, given: dict) -> None:
    numbers = work.chosen(given)
    work.check_free(numbers)
    for number in [*work.chosen_layers(given), *numbers]:
        work.tables[LAYERS].pop(number, None)
        work.tables[GROUPS].pop(number, None)


def copy_layer(work: Work, number: int, group: int | None, by: tuple[int, int]) -> int:
    row = work.tables[LAYERS][number]

    return work.add(LAYERS, {**row, "x": row["x"] + by[0], "y": row["y"] + by[1], "group": group, "is_locked": False})


def copy_group(work: Work, number: int, by: tuple[int, int]) -> int:
    group = work.add(GROUPS, {**work.tables[GROUPS][number], "is_locked": False})
    for layer in layers_in(work.tables, number):
        copy_layer(work, layer, group, by)

    return group


# A copy lies right in front of what it was copied from, and shows the same picture.
def copy(work: Work, given: dict) -> None:
    by = spot(given.get("by", [0, 0]), "by")
    for number in work.chosen(given):
        is_group = number in work.tables[GROUPS]
        group = None if is_group else work.tables[LAYERS][number]["group"]
        made = copy_group(work, number, by) if is_group else copy_layer(work, number, group, by)
        lay(work.tables, [made], group, beside(work, number, [made]) + 1)
        work.made.append(made)


def group(work: Work, given: dict) -> None:
    numbers = work.chosen(given)
    if any(number in work.tables[GROUPS] for number in numbers):
        raise Refused("A group holds layers, not other groups.")

    work.check_free(numbers)
    numbers = sorted(numbers, key=layers_in_order(work.tables).index)
    top = work.tables[LAYERS][numbers[-1]]["group"] or numbers[-1]
    made = work.add(GROUPS, {"name": name_in(given, "Group"), "is_hidden": False, "is_locked": False, "z": 0.0})
    lay(work.tables, [made], None, beside(work, top, [made]) + 1)
    lay(work.tables, numbers, made, 0)
    work.made.append(made)


def ungroup(work: Work, given: dict) -> None:
    for number in work.chosen(given):
        if number not in work.tables[GROUPS]:
            raise Refused(f"{number} is no group.")

        work.check_free([number])
        lay(work.tables, layers_in(work.tables, number), None, beside(work, number, []) + 1)
        del work.tables[GROUPS][number]
