from pixelize.app.api import Refused
from pixelize.scenes.edits import art, canvas, layers, notes, placing, recolour
from pixelize.scenes.edits.work import Work
from pixelize.scenes.records import GROUPS, LAYERS, PICTURES, Tables

MOST_EDITS = 500
EDITS = {"add": art.add, "swap": art.swap, "separate": art.separate, "paint": art.paint, "set": layers.set_layers,
         "move": layers.move, "copy": layers.copy, "remove": layers.remove, "group": layers.group,
         "ungroup": layers.ungroup, "order": placing.order, "canvas": canvas.canvas, "mark": canvas.mark,
         "remove_mark": canvas.remove_mark, "pixelize": art.make_pixel_art,
         "recolour": recolour.recolour, "note": notes.note,
         "answer_note": notes.answer_note, "remove_note": notes.remove_note, "review": notes.review}
# What the reviewer found comes only from a review, not from an agent that says so.
FOR_AGENTS = [name for name in EDITS if name != "review"]


# A group with no layers and a picture nobody shows are gone. A layer whose group went lies on its own.
def tidy(tables: Tables) -> None:
    groups, layers_, pictures = (tables[name] for name in (GROUPS, LAYERS, PICTURES))
    for number, row in list(layers_.items()):
        if row["group"] is not None and row["group"] not in groups:
            layers_[number] = {**row, "group": None}

        if row["picture"] not in pictures:
            del layers_[number]

    for table, field in ((groups, "group"), (pictures, "picture")):
        used = {row[field] for row in layers_.values()}
        for number in [number for number in table if number not in used]:
            del table[number]


def carry_out(work: Work, edits: object) -> None:
    if not isinstance(edits, list) or not 0 < len(edits) <= MOST_EDITS:
        raise Refused(f"Give 1 to {MOST_EDITS} edits.")

    for i, given in enumerate(edits, 1):
        name = given.get("do") if isinstance(given, dict) else None
        if name not in EDITS:
            raise Refused(f"Edit {i}: do is one of {', '.join(EDITS)}.")

        try:
            EDITS[name](work, given)
        except Refused as refused:
            raise Refused(f"{refused} Nothing was changed: edit {i}, {name}, could not be done."
                          if len(edits) > 1 else str(refused)) from None

    tidy(work.tables)
