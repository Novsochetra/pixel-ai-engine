import base64

from PIL import Image

from pixelize.mcp.editor import Editor, Problem, Shown
from pixelize.mcp.scenes import ask, new_scene
from pixelize.mcp.scenes_seen import scene_of
from pixelize.scenes.pictures import as_png

MAX_SIDE = 1024


def new_sprite(editor: Editor, given: dict) -> Shown:
    width, height = given["width"], given["height"]
    if not all(isinstance(side, int) and 1 <= side <= MAX_SIDE for side in (width, height)):
        raise Problem(f"Sprite sides must be whole numbers from 1 to {MAX_SIDE}.")

    return new_scene(editor, {"name": given["name"], "width": width, "height": height,
                              "frame_width": width, "frame_height": height, "frame_shown": False})


def add_sprite_layer(editor: Editor, given: dict) -> Shown:
    scene = scene_of(editor, given["sprite"])
    width, height = scene["width"], scene["height"]
    if max(width, height) > MAX_SIDE:
        raise Problem("Use a sprite-sized scene for this layer.")

    blank = Image.new("RGBA", (width, height))
    png = base64.b64encode(as_png(blank)).decode()
    result = ask(editor, "edit", {"scene": given["sprite"], "edits": [
        {"do": "add", "name": given["name"], "places": [[0, 0]], "png": png, "unique": True},
    ]})
    layer = result["made"][0]

    return f"Added layer {layer} to sprite {given['sprite']}. Open it with open_scene_picture to draw.", []


HANDLERS = {"new_sprite": new_sprite, "add_sprite_layer": add_sprite_layer}
