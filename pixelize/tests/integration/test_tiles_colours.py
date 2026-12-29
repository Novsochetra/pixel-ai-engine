import json

from PIL import Image
from tile_art import pattern
from tiles_page import PAGE, ask, new_set, painting
from web import fetch

from pixelize.colour_sets import few_colours

CODES = ("20140f", "3c281e", "6e503c", "a08264", "d2bea0", "506432")


def colours_of_tiles(server) -> set[str]:
    sheet: Image.Image = server.RequestHandlerClass.tiles.shelf.picture(1, "pixels")

    return {"{:02x}{:02x}{:02x}".format(*colour) for colour in few_colours(sheet)}


def test_tiles_made_with_a_colour_set_use_only_that_and_keep_it_when_it_is_gone(server):
    address = f"http://127.0.0.1:{server.server_address[1]}"
    own = server.RequestHandlerClass.own
    own.save("Bank", CODES)

    given = {"name": "Bank", "paintings": {"pattern": painting(pattern())}, "settings": {"palette": "Bank"}}
    assert ask(address, "new", PAGE, **given)[0] == 200
    assert colours_of_tiles(server) <= set(CODES)

    own.remove("Bank")
    assert ask(address, "change", PAGE, set=1, settings={"palette": "Bank", "middle_dark": 0.2})[0] == 200
    assert colours_of_tiles(server) <= set(CODES)

    assert ask(address, "change", PAGE, set=1, settings={"palette": "No such"})[0] == 400


def test_a_colour_set_is_made_from_tiles(address):
    new_set(address)
    body = json.dumps({"name": "From tiles", "set": 1, "colours": 12}).encode()
    status, answer = fetch(address + "/api/palettes/new", body, PAGE)

    assert status == 200 and 6 <= len(json.loads(answer)["colours"]) <= 12
