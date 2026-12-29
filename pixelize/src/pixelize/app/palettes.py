from pixelize.app.agents import words
from pixelize.app.api import FEWEST_COLOURS, MOST_COLOURS, Refused, listed_palettes, read_object
from pixelize.app.asker import Asker, asker_of
from pixelize.colour_sets import Counts, few_colours, set_of
from pixelize.own_palettes import OwnPalettes, is_free_name
from pixelize.scenes.board import Board as ScenesBoard
from pixelize.scenes.colours import pictures_for_game
from pixelize.scenes.pictures import read_png
from pixelize.tiles.board import Board as TilesBoard

PALETTES = "/api/palettes"
LONGEST_NAME = 40
MOST_PICTURES = 100
USUAL_MOST = 64


# The colour sets, and where the art lies they are made from.
class Shelves:
    def __init__(self, own: OwnPalettes, scenes: ScenesBoard, tiles: TilesBoard) -> None:
        self.own, self.scenes, self.tiles = own, scenes, tiles

    def of_scene(self, number: object) -> list[Counts]:
        scene = self.scenes.find(number)

        return [few_colours(self.scenes.shelf.look(scene.number, look)) for look in pictures_for_game(scene)]

    def of_tiles(self, number: object) -> list[Counts]:
        tiles = self.tiles.find(number)
        if "pixels" not in self.tiles.shelf.names(tiles.number, "pixels"):
            raise Refused(f"{tiles.name} is not made yet.")

        return [few_colours(self.tiles.shelf.picture(tiles.number, "pixels"))]


def sources_in(shelves: Shelves, given: dict) -> list[Counts]:
    pngs = given.get("pngs", [])
    if not isinstance(pngs, list) or len(pngs) > MOST_PICTURES:
        raise Refused(f"pngs holds at most {MOST_PICTURES} pictures in base64.")

    found = [few_colours(read_png(png)) for png in pngs]
    found += shelves.of_scene(given["scene"]) if "scene" in given else []
    found += shelves.of_tiles(given["set"]) if "set" in given else []
    if not any(found):
        raise Refused("Say what to take the colours from: pictures, a scene or a tile set with something drawn.")

    return found


def most_in(given: dict) -> int:
    most = given.get("colours", USUAL_MOST)
    if not isinstance(most, int) or isinstance(most, bool) or not FEWEST_COLOURS <= most <= MOST_COLOURS:
        raise Refused(f"colours must be a whole number from {FEWEST_COLOURS} to {MOST_COLOURS}.")

    return most


def new_palette(shelves: Shelves, given: dict, _: Asker) -> dict:
    name, most = words(given.get("name"), LONGEST_NAME), most_in(given)
    if not is_free_name(name):
        raise Refused("Give the set a short name without any of / : * ? \" < > | that no classic palette has.")

    if shelves.own.codes(name) and given.get("replace") is not True:
        raise Refused(f"There is a colour set {name} already. Choose another name, or replace it if the user agreed.")

    shelves.own.save(name, set_of(sources_in(shelves, given), most))

    return next(each for each in listed_palettes(shelves.own) if each["value"] == name)


def remove_palette(shelves: Shelves, given: dict, asker: Asker) -> dict:
    name = words(given.get("name"), LONGEST_NAME)
    if not asker.is_user:
        raise Refused("Only the user removes a colour set, on the Scenes page.")

    if shelves.own.codes(name) is None:
        raise Refused(f"There is no colour set {name}.")

    shelves.own.remove(name)

    return {}


ACTIONS = {"new": new_palette, "remove": remove_palette}


def palettes_request(shelves: Shelves, action: str, body: bytes, site: str | None) -> dict:
    given = read_object(body)
    action = action.removeprefix("/")
    if action not in ACTIONS:
        raise Refused("Unknown request.")

    return ACTIONS[action](shelves, given, asker_of(given, site))


def palettes_answer(shelves: Shelves, action: str, _: str) -> tuple[dict, str] | None:
    return None if action else ({"palettes": listed_palettes(shelves.own)}, "application/json")
