from pixelize.app.api import Refused
from pixelize.tiles.room.first_room import first_room
from pixelize.tiles.room.grid import BLOCKS

NAMES = {name.split()[0].lower(): block for block, name in BLOCKS.items()}


def read_stroke(stroke: object, columns: int, rows: int) -> tuple[str, int, int, int, int]:
    if not isinstance(stroke, dict) or stroke.get("block") not in NAMES:
        raise Refused(f"Each stroke needs a block: {', '.join(NAMES)}.")

    area = stroke.get("area")
    if not isinstance(area, list) or len(area) != 4 or not all(isinstance(edge, int) for edge in area):
        raise Refused("Each stroke needs an area: [first column, first row, last column, last row].")

    left, top, right, bottom = area
    if not (0 <= left <= right < columns and 0 <= top <= bottom < rows):
        raise Refused(f"That area is outside the room of {columns} columns and {rows} rows.")

    return NAMES[stroke["block"]], left, top, right, bottom


# Lays blocks over areas of the room, one after another, or brings the first room back.
def edited_room(lines: list[str], given: dict) -> list[str]:
    strokes = given.get("strokes", [])
    if not isinstance(strokes, list):
        raise Refused("Send the strokes as a list.")

    blocks = [list(line) for line in (first_room() if given.get("reset") else lines)]
    for stroke in strokes:
        block, left, top, right, bottom = read_stroke(stroke, len(blocks[0]), len(blocks))
        for row in blocks[top:bottom + 1]:
            row[left:right + 1] = [block] * (right - left + 1)

    return ["".join(row) for row in blocks]
