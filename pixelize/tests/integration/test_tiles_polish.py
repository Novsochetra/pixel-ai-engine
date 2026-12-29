import io

from PIL import Image
from test_restart import address_of, running
from tile_art import edges, wall
from tiles_page import PAGE, ask, new_set, painting, sets_at
from web import fetch

RED = "#ff0000"


def picture(address: str, name: str) -> Image.Image:
    body = fetch(f"{address}/api/tiles/picture?set=1&name={name}")[1]

    return Image.open(io.BytesIO(body)).convert("RGBA")


def polish(address: str, name: str, pixels: list, headers: dict | None = PAGE, **given) -> tuple[int, dict]:
    whole = {"set": 1, "edition": sets_at(address)[0]["edition"], "picture": name, "pixels": pixels, **given}

    return ask(address, "polish", headers, **whole)


def reds(image: Image.Image) -> list[int]:
    return [at for at, pixel in enumerate(image.get_flattened_data()) if pixel == (255, 0, 0, 255)]


# A solid pixel of the room's ground, near the middle of a flat piece of it.
def spot_in(room: Image.Image) -> tuple[int, int]:
    x = room.width // 2

    return x, next(y for y in range(room.height - 20, room.height) if room.getpixel((x, y))[3] == 255)


def test_a_pixel_drawn_in_the_room_changes_its_tile_and_every_place_it_shows(address):
    new_set(address)
    x, y = spot_in(picture(address, "room"))
    status, tiles = polish(address, "room", [[x, y, RED]])
    room = picture(address, "room")

    assert status == 200 and (tiles["polished"], tiles["missed"], tiles["state"]) == (1, False, "ready")
    assert room.getpixel((x, y))[0] > 150 and len(reds(picture(address, "pixels"))) == 1
    assert any(reds(picture(address, name)) for name in tiles["made"])


def test_a_pixel_drawn_on_a_tile_shows_in_the_room(address):
    new_set(address)
    before = picture(address, "room")
    polish(address, "bare-mat", [[x, 28, RED] for x in range(512)])

    assert len(reds(picture(address, "bare-mat"))) >= 512
    assert picture(address, "room").tobytes() != before.tobytes()


def test_what_was_there_can_be_drawn_back(address):
    new_set(address)
    before = {name: picture(address, name).tobytes() for name in ("room", "kit", "pixels")}
    red, green, blue, _ = picture(address, "kit").getpixel((40, 20))
    polish(address, "kit", [[40, 20, RED]])
    tiles = polish(address, "kit", [[40, 20, f"#{red:02x}{green:02x}{blue:02x}"]])[1]

    assert tiles["polished"] == 0
    assert {name: picture(address, name).tobytes() for name in before} == before


def test_making_the_tiles_again_keeps_the_touched_pixels(address):
    new_set(address)
    polish(address, "kit", [[40, 20, RED]])
    again = ask(address, "change", PAGE, set=1, settings={"shade": "#101820"})[1]
    assert (again["edition"], again["polished"], again["unfit"]) == (2, 1, 0) and reds(picture(address, "kit"))

    paintings = {"pattern": painting(edges()), "wall": painting(wall())}
    assert ask(address, "change", PAGE, set=1, paintings=paintings)[0] == 400
    assert polish(address, "kit", [[40, 20, RED]])[0] == 400


def test_touch_ups_that_no_longer_fit_are_counted_and_come_back_with_the_old_settings(address):
    new_set(address)
    polish(address, "kit", [[40, 20, RED]])
    other = ask(address, "change", PAGE, set=1, settings={"tile": 32})[1]
    assert (other["polished"], other["unfit"]) == (0, 1)

    back = ask(address, "change", PAGE, set=1, settings={"tile": 16})[1]
    assert (back["polished"], back["unfit"]) == (1, 0) and reds(picture(address, "kit"))


def test_the_touched_pixels_are_there_after_a_restart(tmp_path):
    with running(tmp_path) as server:
        new_set(address_of(server))
        polish(address_of(server), "kit", [[40, 20, RED]])

    with running(tmp_path) as server:
        assert polish(address_of(server), "kit", [[41, 20, RED]])[1]["polished"] == 2


def test_a_touched_pixel_takes_the_users_yes_back(address):
    drawn = new_set(address)["drawn"]
    assert ask(address, "yes", PAGE, set=1, yes=True, drawn=drawn)[1]["yes_at"]

    assert polish(address, "kit", [[40, 20, RED]])[1]["yes_at"] is None


def test_only_the_owner_and_the_user_may_polish(address):
    new_set(address)
    pixels = [[40, 20, RED]]

    assert polish(address, "kit", pixels, None, agent="Another")[0] == 400
    assert polish(address, "kit", pixels, by="Another")[0] == 400
    assert polish(address, "kit", pixels, by="Tiles")[0] == 200
    assert polish(address, "kit", pixels, None, agent="Tiles")[0] == 200


WRONG = ({"edition": 7}, {"name": "pieces"}, {"name": "../set"}, {"pixels": [[1, 2]]}, {"pixels": [[1, 2, "red"]]},
         {"pixels": [[9999, 2, RED]]}, {"pixels": [["1", 2, RED]]}, {"pixels": None})


def test_a_wrong_stroke_is_refused_and_changes_nothing(address):
    new_set(address)
    before = picture(address, "kit").tobytes()
    for given in WRONG:
        status, told = polish(address, **{"name": "kit", "pixels": [[40, 20, RED]], **given})
        assert status == 400 and told["detail"], given

    assert picture(address, "kit").tobytes() == before


def test_a_pixel_in_the_open_air_belongs_to_no_tile(address):
    new_set(address)
    ask(address, "room", PAGE, set=1, strokes=[{"block": "air", "area": [0, 0, 117, 26]}])

    assert polish(address, "room", [[5, 5, RED]])[1]["missed"] is True
