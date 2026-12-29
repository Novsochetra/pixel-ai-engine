def yes_text(tiles: dict) -> str:
    if tiles["state"] != "ready":
        return tiles["problem"] or "It is being made."

    return "The user said yes to it." if tiles["yes_at"] else "The user has not said yes yet."


def listed(tiles: dict) -> str:
    notes = sum(not note["is_done"] for note in tiles["notes"])
    owner = tiles["agent"] or "the user"

    return (f"Set {tiles['number']}, {tiles['name']}, by {owner}. {yes_text(tiles)} "
            f"{len(tiles['marks'])} marks, {notes} open notes.")


# A spot of the room, or of an earlier step's picture: what is wrong there is wrong in every tile made of it.
def spot(item: dict) -> str:
    if not item["box"]:
        return "not in this room"

    place = "" if item["step"] == "room" else f" of picture {item['picture']} in step {item['step']}"

    return f"at {item['box']}{place}"


# Pixels the user or an agent drew stay when a set is made again, where the same art is still there.
def by_hand(tiles: dict) -> list[str]:
    drawn, lost = tiles["polished"], tiles["unfit"]
    kept = [f"{drawn} pixels were changed by hand; they stay when the set is made again."] if drawn else []

    return kept + ([f"{lost} pixels changed by hand no longer fit the new art, so they are not on it."] if lost else [])


# What an agent must know after each step: the marks, the user's notes, the room's size and the decor there is.
def told(tiles: dict) -> str:
    room, tile = tiles["room"], tiles["tile"]
    marks = [f"Mark {i}, {mark['check']}, {spot(mark)}: {mark['words']}"
             for i, mark in enumerate(tiles["marks"], 1)]
    notes = [f"The user's note {note['number']}{', done' if note['is_done'] else ''}, {spot(note)}: "
             f"{note['words']}" for note in tiles["notes"]]
    decor = [f"Decor piece {i}: {right - left}x{bottom - top} pixels."
             for i, (left, top, right, bottom) in enumerate(tiles["decor"], 1)]
    placed = [f"Decor {item['number']} is piece {item['piece']} at {item['x']},{item['y']}."
              for item in tiles["placed"]]
    size = f"The room has {len(room[0])} columns of {tile} pixels and {len(room)} rows of {tile // 2}."

    return "\n".join([listed(tiles), size, *by_hand(tiles), *marks, *notes, *decor, *placed])
