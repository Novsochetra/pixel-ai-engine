import io

from PIL import Image
from tiles_page import PAGE, ask, new_set, sets_at
from web import fetch

from pixelize.tiles import work


def test_a_set_is_made_and_each_step_has_its_picture(address):
    tiles = new_set(address)

    assert (tiles["state"], tiles["steps_done"], tiles["marks"], tiles["yes_at"]) == ("ready", 6, [], None)
    assert {"kit", "mat", "fill", "fringe", "bare-kit", "bare-mat", "cover", "corner", "decor"} == set(tiles["made"])
    for name in ("painting-pattern", "pieces", "pixels", "kit", "room", "block", "bareblock"):
        status, png = fetch(f"{address}/api/tiles/picture?set=1&name={name}")
        assert status == 200 and Image.open(io.BytesIO(png)).format == "PNG", name


def test_each_step_shows_as_it_is_done(address, monkeypatch):
    seen, show = [], work.show_pictures

    def show_and_look(*given):
        show(*given)
        seen.append(sets_at(address)[0]["steps_done"])

    monkeypatch.setattr(work, "show_pictures", show_and_look)
    new_set(address)

    assert seen == [2, 3, 4, 5]


def test_only_the_user_says_yes_and_new_tiles_need_a_new_one(address):
    tiles = new_set(address)
    said = {"set": 1, "drawn": tiles["drawn"], "yes": True}

    assert ask(address, "yes", agent="Tiles", **said)[0] == 400 and sets_at(address)[0]["yes_at"] is None
    assert ask(address, "yes", PAGE, **{**said, "drawn": 1})[0] == 400
    assert ask(address, "yes", PAGE, **said)[1]["yes_at"]
    assert ask(address, "change", agent="Tiles", set=1, settings={"colours": 24})[1]["yes_at"] is None


def test_a_set_belongs_to_the_agent_that_made_it(address):
    new_set(address)
    stroke = {"block": "ground", "area": [0, 3, 2, 3]}

    status, told = ask(address, "room", agent="Another", set=1, strokes=[stroke])
    assert status == 400 and "belongs to Tiles" in told["detail"]
    assert ask(address, "room", set=1, strokes=[stroke])[0] == 400
    assert ask(address, "room", PAGE, set=1, strokes=[stroke])[1]["room"][3].startswith("###")


def test_a_note_of_the_user_is_answered_by_the_agent_and_taken_away_by_the_user(address):
    new_set(address)
    ask(address, "note", PAGE, set=1, words="cut off here", box=[10, 20, 30, 40])
    answered = ask(address, "answer", agent="Tiles", set=1, note=1, answer="Whole stone now")[1]["notes"][0]

    assert (answered["words"], answered["answer"], answered["is_done"]) == ("cut off here", "Whole stone now", True)
    assert ask(address, "answer", agent="Tiles", set=1, note=1, remove=True)[0] == 400
    assert ask(address, "answer", PAGE, set=1, note=1, remove=True)[1]["notes"] == []


def test_decor_is_laid_and_taken_away_again(address):
    new_set(address)
    laid = ask(address, "decor", PAGE, set=1, add={"piece": 1, "x": 40, "y": 60})[1]["placed"]
    ask(address, "decor", PAGE, set=1, add={"piece": 3, "x": 90, "y": 60})

    assert [(item["piece"], item["x"], item["y"]) for item in laid] == [(1, 40, 60)]
    assert ask(address, "decor", PAGE, set=1, add={"piece": 9, "x": 0, "y": 0})[0] == 400
    assert [item["piece"] for item in ask(address, "decor", PAGE, set=1, remove=1)[1]["placed"]] == [3]
    assert ask(address, "decor", PAGE, set=1, clear=True)[1]["placed"] == []
