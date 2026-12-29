from pixelize.app.agents import LONGEST_NAME, words
from pixelize.scenes.edits.work import Work, name_in, whole_number, yes_or_no
from pixelize.scenes.records import FACTS, LARGEST_HEIGHT, LARGEST_WIDTH, MARKS, ONLY

SIZES = {"width": LARGEST_WIDTH, "height": LARGEST_HEIGHT, "frame_width": 4096, "frame_height": 4096}


def facts_in(given: dict) -> dict:
    found: dict[str, object] = {name: whole_number(given[name], name, 1, most)
                                for name, most in SIZES.items() if name in given}
    found |= {name: whole_number(given[name], name) for name in ("frame_x", "frame_y") if name in given}
    if "name" in given:
        found["name"] = name_in(given)

    if "folder" in given:
        found["folder"] = words(given["folder"], LONGEST_NAME)

    if "frame_shown" in given:
        found["is_frame_shown"] = yes_or_no(given["frame_shown"], "frame_shown")

    return found


def canvas(work: Work, given: dict) -> None:
    work.change(FACTS, ONLY, **facts_in(given))


# A name at a place along the scene, such as where a zone begins. It is only a sign: it holds no layers.
def mark(work: Work, given: dict) -> None:
    fields = {"name": name_in(given)} if "name" in given else {}
    fields |= {"x": whole_number(given["x"], "x")} if "x" in given else {}
    if "mark" in given:
        work.row(MARKS, given["mark"])
        work.change(MARKS, given["mark"], **fields)
    else:
        work.add(MARKS, {"name": name_in(given), "x": whole_number(given.get("x"), "x")})


def remove_mark(work: Work, given: dict) -> None:
    work.row(MARKS, given.get("mark"))
    del work.tables[MARKS][given["mark"]]
