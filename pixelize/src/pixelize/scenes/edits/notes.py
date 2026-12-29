from pixelize.app.agents import LONGEST_NOTE, words
from pixelize.app.api import Refused
from pixelize.scenes.edits.work import Work, spot, whole_number, yes_or_no
from pixelize.scenes.records import NOTES

# The reviewer says exactly which pixels to set, which takes more words than a remark.
LONGEST_FIX = 800
MOST_PLACES = 20


def box_in(value: object) -> list[int]:
    if not isinstance(value, list) or len(value) != 4:
        raise Refused("box must be [left, top, right, bottom].")

    left, top = spot(value[:2], "box")
    right, bottom = spot(value[2:], "box")

    return [min(left, right), min(top, bottom), max(left, right), max(top, bottom)]


# Where the game's screen was when it looked wrong, for a spot that shows only while the scene scrolls.
def scroll_at(given: dict) -> int | None:
    return None if given.get("scroll") is None else whole_number(given["scroll"], "scroll")


def keep_note(work: Work, given: dict, is_review: bool) -> None:
    text = words(given.get("words"), LONGEST_NOTE)
    if not text:
        raise Refused("Say in words what looks wrong there.")

    row = {"words": text, "fix": words(given.get("fix"), LONGEST_FIX), "answer": "", "is_done": False,
           "box": box_in(given.get("box")), "by": work.who, "is_review": is_review, "scroll": scroll_at(given)}
    work.made.append(work.add(NOTES, row))


# A spot that looks wrong, with what to do there. It stays until somebody says it is done.
def note(work: Work, given: dict) -> None:
    keep_note(work, given, is_review=False)


# A new review takes the place of what the last one left open there, so the two never lie on each other.
def review(work: Work, given: dict) -> None:
    left, top, right, bottom = box_in(given.get("box"))
    places = given.get("places")
    if not isinstance(places, list) or len(places) > MOST_PLACES or not all(isinstance(each, dict) for each in places):
        raise Refused(f"places holds at most {MOST_PLACES} notes.")

    for number, row in list(work.tables[NOTES].items()):
        across, down = (row["box"][0] + row["box"][2]) / 2, (row["box"][1] + row["box"][3]) / 2
        is_open = row["is_review"] and not row["is_done"] and row["scroll"] == scroll_at(given)
        if is_open and left <= across <= right and top <= down <= bottom:
            del work.tables[NOTES][number]

    for place in places:
        keep_note(work, {**place, "scroll": scroll_at(given)}, is_review=True)


def answer_note(work: Work, given: dict) -> None:
    work.row(NOTES, given.get("note"))
    fields: dict[str, object] = {"is_done": yes_or_no(given.get("done", True), "done")}
    if "answer" in given:
        fields["answer"] = words(given["answer"], LONGEST_NOTE)

    work.change(NOTES, given["note"], **fields)


def remove_note(work: Work, given: dict) -> None:
    row = work.row(NOTES, given.get("note"))
    if work.who and row["by"] != work.who:
        raise Refused("Only the user takes that note away. Answer it with answer_note.")

    del work.tables[NOTES][given["note"]]
