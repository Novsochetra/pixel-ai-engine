from collections.abc import Callable
from dataclasses import dataclass

from PIL import Image, ImageDraw, ImageOps

from pixelize.scenes.order import layers_in_order
from pixelize.scenes.records import GROUPS, LAYERS, PICTURES, Scene
from pixelize.scenes.scroll import Span, lay_of, places_of

Box = tuple[int, int, int, int]
CLEAR = (0, 0, 0, 0)
FRAME_COLOUR = (255, 210, 63, 255)


# What a drawing of a scene shows: all of it as the page does, or only some layers, or only what the game gets.
@dataclass(frozen=True)
class Wanted:
    box: Box
    only: frozenset[int] | None = None
    has_guides: bool = True
    has_frame: bool = False
    # Where the screen's left edge is, to see each layer where the game would show it then.
    scroll: int | None = None


def is_shown(scene: Scene, number: int, wanted: Wanted) -> bool:
    row = scene.tables[LAYERS][number]
    if wanted.only is not None:
        return number in wanted.only or row["group"] in wanted.only

    is_hidden = row["is_hidden"] or scene.tables[GROUPS].get(row["group"], {}).get("is_hidden")

    return not is_hidden and (wanted.has_guides or not row["is_guide"])


def box_of(scene: Scene, number: int) -> Box:
    row = scene.tables[LAYERS][number]
    picture = scene.tables[PICTURES][row["picture"]]

    return row["x"], row["y"], row["x"] + picture["width"], row["y"] + picture["height"]


# Lays it with its corner there, but only between the columns of the span. alpha_composite refuses a place left of or
# above the canvas, so the picture is cut to what is inside.
def lay_picture(canvas: Image.Image, picture: Image.Image, corner: tuple[int, int], span: Span) -> None:
    x, y = corner
    left, top = max(x, span[0], 0), max(y, 0)
    right, bottom = min(x + picture.width, span[1], canvas.width), min(y + picture.height, canvas.height)
    if left < right and top < bottom:
        canvas.alpha_composite(picture, (left, top), (left - x, top - y, right - x, bottom - y))


def draw_frame(canvas: Image.Image, scene: Scene, box: Box) -> None:
    facts = scene.facts
    left, top = facts["frame_x"] - box[0], facts["frame_y"] - box[1]
    around = (left - 1, top - 1, left + facts["frame_width"], top + facts["frame_height"])
    ImageDraw.Draw(canvas).rectangle(around, outline=FRAME_COLOUR)


def drawn(scene: Scene, wanted: Wanted, look: Callable[[int, str], Image.Image]) -> Image.Image:
    left, top, right, bottom = wanted.box
    canvas = Image.new("RGBA", (right - left, bottom - top), CLEAR)
    lay = lay_of(scene, wanted.scroll)
    for number in layers_in_order(scene.tables):
        row = scene.tables[LAYERS][number]
        facts = scene.tables[PICTURES][row["picture"]]
        is_level = row["y"] < bottom and row["y"] + facts["height"] > top
        places = places_of(row, facts["width"], (left, right), lay) if is_level else []
        if not places or not is_shown(scene, number, wanted):
            continue

        picture = look(scene.number, facts["look"])
        picture = ImageOps.mirror(picture) if row["is_mirrored"] else picture
        for place in places:
            span = place.span[0] - left, place.span[1] - left
            lay_picture(canvas, picture, (place.x - left, row["y"] - top), span)

    if wanted.has_frame and wanted.scroll is None and scene.facts["is_frame_shown"]:
        draw_frame(canvas, scene, wanted.box)

    return canvas
