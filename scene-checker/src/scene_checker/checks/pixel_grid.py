from PIL import Image

from scene_checker.checks.pixels import steps_across, turned

SIDE = 48
CLEAR_STEP = 10
# Colour changes fall on every column in art of one pixel. In art made larger, they leave whole
# columns empty: each second one at 2 times, each third one at 1.5 times.
REPEATS = (2, 3, 4, 5, 6)
SMALLEST = 1.5
EMPTY = 0.02
FEWEST_CHANGES = 0.06
MOST = 0.5

Sizes = dict[tuple[int, int], float]


def changes_by_column(picture: Image.Image) -> list[list[float]]:
    steps = steps_across(picture).point(lambda value: 1 if value >= CLEAR_STEP else 0).convert("F")
    rows = max(1, picture.height // SIDE)
    small = steps.crop((0, 0, steps.width, min(steps.height, rows * SIDE))).resize((steps.width, rows), Image.BOX)
    values = list(small.get_flattened_data())

    return [values[row * steps.width:(row + 1) * steps.width] for row in range(rows)]


def size_of(changes: list[float]) -> float | None:
    total = sum(changes)
    if total / len(changes) < FEWEST_CHANGES:
        return None

    largest = 1.0
    for repeat in REPEATS:
        phases = [sum(changes[start::repeat]) for start in range(repeat)]
        size = repeat / sum(value > EMPTY * total / repeat for value in phases)
        largest = max(largest, size if size >= SMALLEST else 1.0)

    return largest


def sizes(picture: Image.Image) -> Sizes:
    across, down = changes_by_column(picture), changes_by_column(turned(picture))
    found = {}
    for row in range(picture.height // SIDE):
        for column in range(picture.width // SIDE):
            wide = size_of(across[row][column * SIDE:(column + 1) * SIDE])
            high = size_of(down[column][row * SIDE:(row + 1) * SIDE])
            if wide and high:
                found[column, row] = min(wide, high)

    return found


# When most of a picture is made larger, that size is the normal one and the rest is odd.
def usual(found: Sizes) -> float:
    larger = [size for size in found.values() if size > 1]
    if not found or len(larger) < MOST * len(found):
        return 1.0

    return max(set(larger), key=larger.count)


def first_edge(picture: Image.Image, size: int) -> int:
    changes = [sum(column) for column in zip(*changes_by_column(picture), strict=True)]
    phases = [sum(changes[start::size]) for start in range(size)]

    return (phases.index(max(phases)) + 1) % size
