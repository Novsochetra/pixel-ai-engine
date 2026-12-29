from collections.abc import Callable
from dataclasses import dataclass

from PIL import Image, ImageDraw, ImageOps

from pixelize.scenes.order import layers_in_order
from pixelize.scenes.records import GROUPS, LAYERS, PICTURES, Scene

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


def meet(one: Box, other: Box) -> bool:
    return one[0] < other[2] and other[0] < one[2] and one[1] < other[3] and other[1] < one[3]


def in_view(scene: Scene, wanted: Wanted) -> list[int]:
    return [number for number in layers_in_order(scene.tables)
            if is_shown(scene, number, wanted) and meet(box_of(scene, number), wanted.box)]


def draw_frame(canvas: Image.Image, scene: Scene, box: Box) -> None:
    facts = scene.facts
    left, top = facts["frame_x"] - box[0], facts["frame_y"] - box[1]
    around = (left - 1, top - 1, left + facts["frame_width"], top + facts["frame_height"])
    ImageDraw.Draw(canvas).rectangle(around, outline=FRAME_COLOUR)


def drawn(scene: Scene, wanted: Wanted, look: Callable[[int, str], Image.Image]) -> Image.Image:
    left, top, right, bottom = wanted.box
    canvas = Image.new("RGBA", (right - left, bottom - top), CLEAR)
    for number in in_view(scene, wanted):
        row = scene.tables[LAYERS][number]
        picture = look(scene.number, scene.tables[PICTURES][row["picture"]]["look"])
        picture = ImageOps.mirror(picture) if row["is_mirrored"] else picture
        # Only the part inside: alpha_composite refuses a place left of or above the canvas.
        at = max(row["x"], left), max(row["y"], top)
        canvas.alpha_composite(picture, (at[0] - left, at[1] - top), (at[0] - row["x"], at[1] - row["y"]))

    if wanted.has_frame and scene.facts["is_frame_shown"]:
        draw_frame(canvas, scene, wanted.box)

    return canvas
