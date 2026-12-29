import io
import json
from math import ceil
from urllib.parse import urlencode

from PIL import Image

from pixelize.mcp.editor import Editor, Problem, Shown
from pixelize.mcp.preview import LONGEST_SIDE, close_up, whole_box, with_rulers, zoom_for
from pixelize.mcp.scenes_text import Box, box_of, pictures_of, told

# A wide area comes in parts, one under the other; a wider one still comes shrunk, only to find one's way.
MOST_PARTS = 5
AROUND = 24


def ask(editor: Editor, action: str, body: dict) -> dict:
    return json.loads(editor.fetch(f"/api/scenes/{action}", {**body, "agent": editor.agent or "Claude"}))


def scene_of(editor: Editor, number: int) -> dict:
    query = urlencode({"scene": number, "agent": editor.agent or "Claude"})
    scenes = json.loads(editor.fetch("/api/scenes"))["scenes"]
    if all(scene["number"] != number for scene in scenes):
        raise Problem("There is no such scene. List them with list_scenes.")

    return json.loads(editor.fetch(f"/api/scenes/one?{query}"))


def screen_of(scene: dict, scroll: int | None = None) -> Box:
    left, top = scene["frame_x"] if scroll is None else scroll, scene["frame_y"]

    return left, top, left + scene["frame_width"], top + scene["frame_height"]


def drawn(editor: Editor, scene: dict, box: Box, more: dict) -> Image.Image:
    query = urlencode({"scene": scene["number"], "box": ",".join(map(str, box)), **more})

    return Image.open(io.BytesIO(editor.fetch(f"/api/scenes/look?{query}"))).convert("RGBA")


def shown_parts(image: Image.Image, box: Box) -> tuple[str, list[Image.Image]]:
    if image.width <= LONGEST_SIDE * MOST_PARTS and image.height <= LONGEST_SIDE:
        lefts = range(0, image.width, LONGEST_SIDE)
        parts = [(left, 0, min(left + LONGEST_SIDE, image.width), image.height) for left in lefts]

        return "", [with_rulers(image.crop(part), (part[0] + box[0], box[1], part[2] + box[0], box[3]), zoom_for(part))
                    for part in parts]

    times = ceil(max(image.size) / (2 * LONGEST_SIDE))
    small = image.resize((max(1, image.width // times), max(1, image.height // times)), Image.BOX)

    return (f"\nIt is shown {times} times smaller, only to find your way: look at areas of at most "
            f"{LONGEST_SIDE}x{LONGEST_SIDE} to judge it."), [close_up(small, whole_box(small), 1)]


def seen(editor: Editor, scene: dict, box: Box, more: dict) -> Shown:
    words, pictures = shown_parts(drawn(editor, scene, box, more), box)

    return told(scene, box, more.get("scroll")) + words, pictures


def changed_box(scene: dict) -> Box | None:
    pictures = pictures_of(scene)
    boxes = [box_of(layer, pictures) for layer in scene["layers"] if layer["id"] in scene["last"].get("layers", [])]
    if not boxes:
        return None

    lefts, tops, rights, bottoms = zip(*boxes, strict=True)

    return min(lefts) - AROUND, min(tops) - AROUND, max(rights) + AROUND, max(bottoms) + AROUND


def after_change(editor: Editor, scene: dict, words: str) -> Shown:
    box = changed_box(scene)
    if box is None:
        return f"{words} No layer shows it.", []

    text, pictures = seen(editor, scene, box, {"frame": 1})

    return f"{words} Look at the result: fix or undo what is not right.\n{text}", pictures
