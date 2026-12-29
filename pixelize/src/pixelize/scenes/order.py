from pixelize.scenes.records import GROUPS, LAYERS, Tables

# Each layer and group has a z: the higher one is in front. A layer in a group has its z among the group's own
# layers, so the layers of a group always lie together. Everybody changes only the z of what they move, which
# lets two agents work on one scene.
CLOSEST = 1e-6


def group_of(tables: Tables, number: int) -> int | None:
    return tables[LAYERS].get(number, {}).get("group")


def z_of(tables: Tables, number: int) -> float:
    return (tables[LAYERS].get(number) or tables[GROUPS][number])["z"]


# From the back to the front.
def siblings(tables: Tables, group: int | None) -> list[int]:
    found = [number for number, layer in tables[LAYERS].items() if layer["group"] == group]
    found += tables[GROUPS] if group is None else []

    return sorted(found, key=lambda number: (z_of(tables, number), number))


def layers_in(tables: Tables, number: int) -> list[int]:
    return siblings(tables, number) if number in tables[GROUPS] else [number]


def layers_in_order(tables: Tables) -> list[int]:
    return [layer for number in siblings(tables, None) for layer in layers_in(tables, number)]


def set_z(tables: Tables, number: int, z: float) -> None:
    name = LAYERS if number in tables[LAYERS] else GROUPS
    tables[name][number] = {**tables[name][number], "z": z}


def spread(low: float | None, high: float | None, count: int) -> list[float]:
    if low is None:
        low = (high or 0) - count - 1

    gap = 1 if high is None else (high - low) / (count + 1)

    return [low + gap * i for i in range(1, count + 1)]


# Lays them together, in the order given, at a place among the others of that group.
def lay(tables: Tables, numbers: list[int], group: int | None, place: int) -> None:
    others = [number for number in siblings(tables, group) if number not in numbers]
    for number in numbers:
        if number in tables[LAYERS]:
            tables[LAYERS][number] = {**tables[LAYERS][number], "group": group}

    low = z_of(tables, others[place - 1]) if place > 0 else None
    high = z_of(tables, others[place]) if place < len(others) else None
    heights = spread(low, high, len(numbers))
    if low is not None and high is not None and heights[0] - low < CLOSEST:
        numbers = [*others[:place], *numbers, *others[place:]]
        heights = [float(i) for i in range(1, len(numbers) + 1)]

    for number, z in zip(numbers, heights, strict=True):
        set_z(tables, number, z)
