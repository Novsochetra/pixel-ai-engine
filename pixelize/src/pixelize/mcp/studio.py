import json

from pixelize.app.animation import animation
from pixelize.mcp.catalog import AREA, PICTURE, tool
from pixelize.mcp.editor import Editor, Shown, image_of, title
from pixelize.mcp.tools import full_path


def number(low, high):
    return {"type": "integer", "minimum": low, "maximum": high}


HEX = {"type": "string", "pattern": "^#[0-9a-fA-F]{6}$"}
NAME = {"type": "string", "minLength": 1, "maxLength": 60}
DESIGN = {
    "effect": {"enum": ["blank", "particles", "fire", "sparks", "smoke", "lightning"]},
    "size": {"enum": [16, 32, 48, 64]}, "count": number(4, 16), "colour": HEX, "endColour": HEX,
    "fps": {"enum": [4, 6, 8, 10, 12, 15, 20, 24, 30]}, "loop": {"type": "boolean"},
    "shape": {"enum": ["point", "ring", "line"]}, "particles": number(1, 64), "radius": number(1, 5),
    "lifetime": number(10, 100), "direction": number(0, 360), "spread": number(0, 360),
    "speed": number(0, 100), "gravity": number(-100, 100), "area": number(0, 50),
    "opacity": number(0, 100), "glow": number(0, 4), "trail": number(0, 6), "seed": number(1, 9999),
}

TOOLS = [
    tool("inspect_studio", "See reference image, AI locks, latest review feedback and pixel and animation warnings.",
         {"picture": PICTURE}, ["picture"]),
    tool("show_cursor", "Mark your work area on the sheet. Omit area to clear your cursor.",
         {"picture": PICTURE, "area": AREA}, ["picture"]),
    tool("create_vfx", "Open editable frames. Blank keeps every empty frame. Particles use degrees clockwise "
         "from up and percentages for speed, gravity, area, lifetime and opacity. Saved loads a library name.",
         {**DESIGN, "effect": {"enum": [*DESIGN["effect"]["enum"], "saved"]}, "name": NAME}, ["effect"]),
    tool("save_vfx", "Register a new named design in My VFX. Supply a recipe or a picture number for a "
         "single row of edited square frames. Existing names are protected.",
         {**DESIGN, "name": NAME, "picture": PICTURE}, ["name"]),
    tool("list_vfx", "List saved My VFX designs in this browser.", {}, []),
    tool("export_animation", "Export the active frame sequence with timing to a new absolute path. "
         "Open frames first. ZIP contains the full sheet PNG and sequence JSON.", {
             "picture": PICTURE, "path": {"type": "string", "pattern": r"\.(gif|webp|zip)$"},
         }, ["picture", "path"]),
]


def inspect(editor: Editor, given: dict) -> Shown:
    answer = editor.ask({"do": "inspectStudio", "picture": given["picture"]})
    reference = answer.get("referenceUrl")
    return title(answer) + "\n" + json.dumps(answer["checks"]), [image_of(reference)] if reference else []


def cursor(editor: Editor, given: dict) -> Shown:
    answer = editor.ask({"do": "cursor", "agent": editor.agent, "picture": given["picture"], "area": given.get("area")})
    return title(answer), []


def effect(editor: Editor, given: dict) -> Shown:
    answer = editor.ask({**given, "do": "effect", "agent": editor.agent})
    return title(answer), [image_of(answer["png"])]


def export(editor: Editor, given: dict) -> Shown:
    path = full_path(given["path"])
    answer = editor.ask({"do": "animation", "picture": given["picture"]})
    data, _ = animation({**answer, "format": path.suffix[1:].lower()})
    with path.open("xb") as output:
        output.write(data)

    return f"Exported {len(answer['frames'])} frames to {path}.", []


def library(editor: Editor, given: dict) -> Shown:
    action = "saveVfx" if "name" in given else "listVfx"
    return json.dumps(editor.ask({**given, "do": action})), []


HANDLERS = {"list_vfx": library, "save_vfx": library,
            "inspect_studio": inspect, "show_cursor": cursor, "create_vfx": effect, "export_animation": export}
