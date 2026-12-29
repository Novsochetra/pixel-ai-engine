from pixelize.tiles.room.grid import AIR, GROUND, HOLE, WATER

ROWS = 27
END = ROWS - 1
# Each stroke: a block, then its first and last column and first and last row. Later ones lie over earlier ones.
STROKES = [
    # flat ground, half and full steps up, then a cliff
    (GROUND, 0, 7, 18, END), (GROUND, 8, 9, 17, END), (GROUND, 10, 11, 16, END), (GROUND, 12, 14, 14, END),
    (GROUND, 15, 20, 12, END), (GROUND, 21, 27, 22, END), (GROUND, 28, 33, 21, END), (GROUND, 34, 40, 19, END),
    # a ceiling with an overhang, which runs into a wall
    (GROUND, 24, 44, 0, 3), (GROUND, 28, 32, 0, 7), (GROUND, 41, 44, 0, END),
    # a long wall with a hole in it
    (GROUND, 45, 86, 4, END), (HOLE, 50, 56, 12, 17),
    # a thin ledge, a whole one, a lone block and a pillar
    (GROUND, 87, 99, 18, END), (GROUND, 89, 92, 12, 12), (GROUND, 91, 95, 6, 7), (GROUND, 98, 98, 8, 9),
    (GROUND, 95, 95, 12, 17),
    # a gap with water, a bridge that ends over it, then half steps down
    (WATER, 100, 107, 20, END), (GROUND, 100, 103, 18, 18), (GROUND, 108, 111, 18, END), (GROUND, 112, 113, 19, END),
    (GROUND, 114, 117, 20, END),
]
COLUMNS = 118


def first_room() -> list[str]:
    blocks = [[AIR] * COLUMNS for _ in range(ROWS)]
    for block, left, right, top, bottom in STROKES:
        for row in blocks[top:bottom + 1]:
            row[left:right + 1] = [block] * (right - left + 1)

    return ["".join(row) for row in blocks]
