from pixelize.app.api import MOST_COLOURS, MOST_FREE, colours_named
from pixelize.convert import limited
from pixelize.scenes.edits.art import show_drawn
from pixelize.scenes.edits.work import Work, whole_number
from pixelize.scenes.records import LAYERS, PICTURES


# Every pixel takes the nearest colour of the set, so all art of a zone shares one. No pixel moves.
def recolour(work: Work, given: dict) -> None:
    free = whole_number(given.get("free", 0), "free", 0, MOST_FREE)
    colours = colours_named(work.own, str(given.get("palette", "")), MOST_COLOURS, free)
    work.check_free(work.chosen(given))
    for picture in dict.fromkeys(work.tables[LAYERS][number]["picture"] for number in work.chosen_layers(given)):
        show_drawn(work, picture, limited(work.open_look(work.tables[PICTURES][picture]["look"]), colours))
