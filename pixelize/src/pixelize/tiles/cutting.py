from dataclasses import replace

from PIL import Image

from pixelize.app.api import Refused
from pixelize.tiles.art import mirrored
from pixelize.tiles.decor import decor_pieces
from pixelize.tiles.painting import ORDER, SAMPLE, cleared, edge_boxes, groups, sunk, toned, whole_box
from pixelize.tiles.pattern import pattern_pieces
from pixelize.tiles.settings import Settings
from pixelize.tiles.whole import OPEN

# A set is made from one block painted whole, or from a painted wall and its painted edges. Each of the others
# takes the place of one piece, or adds something to lay on top.
PAINTINGS = ("pattern", "wall", "edges", *ORDER, "cover", "decor")
Pictures = dict[str, Image.Image]


# The one thing on a painting made for a single piece.
def only_piece(painting: Image.Image) -> Image.Image:
    picture = cleared(painting)
    largest = max(groups(picture, SAMPLE), key=len, default=None)
    if largest is None:
        raise Refused("That painting shows nothing on its magenta ground.")

    return picture.crop(whole_box(picture, largest))


def is_enough(names: set[str]) -> bool:
    return "pattern" in names or {"wall", "edges"} <= names


# Without a painted wall the middle is the block's own, dark and flat on purpose.
def settings_for(names: set[str], settings: Settings) -> Settings:
    return settings if "wall" in names else replace(settings, middle_dark=1)


# The pieces cut out of a block, by the sides that reach on into what is painted beside them.
def open_sides(names: set[str]) -> dict[str, str]:
    return {name: sides for name, sides in OPEN.items() if name not in names} if "pattern" in names else {}


def edge_pieces(paintings: Pictures) -> Pictures:
    if "pattern" in paintings:
        return pattern_pieces(cleared(paintings["pattern"]))

    edges = cleared(paintings["edges"])

    return {name: edges.crop(box) for name, box in edge_boxes(edges).items()}


def cut_wall(painting: Image.Image, settings: Settings) -> Image.Image:
    picture = painting.convert("RGBA")
    lowered = picture.crop((0, min(settings.wall_from, picture.height // 2), picture.width, picture.height))
    wall = toned(lowered, settings.wall_grey, settings.wall_light)

    return sunk(wall, settings.middle_dark) if settings.middle_dark else wall


def cut_pieces(paintings: Pictures, settings: Settings) -> Pictures:
    found = edge_pieces(paintings)
    found |= {name: only_piece(paintings[name]) for name in (*ORDER, "cover") if name in paintings}
    found |= {name: mirrored(found[other]) for name, other in settings.turned.items()}
    found = {name: toned(piece, settings.edge_grey, settings.edge_light) for name, piece in found.items()}
    if "wall" in paintings:
        found["wall"] = cut_wall(paintings["wall"], settings)

    # Decor stands in front, so it keeps its strong colours.
    return found | (decor_pieces(cleared(paintings["decor"])) if "decor" in paintings else {})
