import base64
import json

from pixelize.mcp.catalog import tool
from pixelize.mcp.editor import Editor, Problem, Shown
from pixelize.mcp.tools import full_path
from pixelize.palettes import FEWEST_COLOURS

SHOWN = 256

TOOLS = [
    tool("list_colour_sets", "List the colour sets made on this computer, with their colours. All art of a zone looks "
         "of one piece when it is made with one set: give its name as palette in open_picture, make_tiles and "
         "change_scene.", {}, []),
    tool("make_colour_set", "Make a named set of colours from finished art the user likes: picture files, a scene, a "
         "tile set, or some of each. The most alike colours become one until so many are left.", {
             "name": {"type": "string", "description": "Such as the zone or mission it is for"},
             "paths": {"type": "array", "items": {"type": "string"}, "description": "Whole paths of pictures"},
             "scene": {"type": "integer", "description": "A scene's number: all the game gets of it"},
             "set": {"type": "integer", "description": "A tile set's number"},
             "colours": {"type": "integer", "minimum": FEWEST_COLOURS, "maximum": 256, "description": "The most; 64 if "
                         "left out"},
             "replace": {"type": "boolean", "description": "Replace a set of that name; only when the user agreed. Art "
                         "already made with it stays as it is"},
         }, ["name"]),
]


def told(found: dict) -> str:
    return f"{found['value']}: {len(found['colours'])} colours, {' '.join(found['colours'][:SHOWN])}"


def list_colour_sets(editor: Editor, _: dict) -> Shown:
    sets = json.loads(editor.fetch("/api/palettes"))["palettes"]

    return "\n".join(map(told, sets)) or "There is no colour set yet. Make one with make_colour_set.", []


def png_at(text: str) -> str:
    path = full_path(text)
    if not path.is_file():
        raise Problem(f"{path} not found.")

    return base64.b64encode(path.read_bytes()).decode()


def make_colour_set(editor: Editor, given: dict) -> Shown:
    body = {name: value for name, value in given.items() if name != "paths"}
    body |= {"pngs": [png_at(path) for path in given.get("paths", [])], "agent": editor.agent or "Claude"}

    return f"Made {told(json.loads(editor.fetch('/api/palettes/new', body)))}", []


HANDLERS = {"list_colour_sets": list_colour_sets, "make_colour_set": make_colour_set}
