import json

from pixelize.mcp.catalog import tool
from pixelize.mcp.editor import Editor, Shown, image_of, title

LABEL = {"type": "string", "minLength": 1, "maxLength": 48}
TARGET = {"character": LABEL, "animation": LABEL, "direction": {"enum": ["S", "SW", "W", "NW", "N", "NE", "E", "SE"]},
          "layer": LABEL}
TOOLS = [
    tool("find_character_vfx", "Search My VFX and installed packs for effects to attach. Returns up to 50 IDs.",
         {"query": {"type": "string"}}, []),
    tool("attach_character_vfx", "Attach an effect from find_character_vfx to a direction from a one-based frame. "
         "An existing attachment requires replace=true.", {
             **TARGET, "effect": {"type": "string"}, "frame": {"type": "integer", "minimum": 1, "maximum": 32},
             "x": {"type": "integer", "minimum": -128, "maximum": 128},
             "y": {"type": "integer", "minimum": -128, "maximum": 128}, "replace": {"type": "boolean"},
         }, ["character", "animation", "effect", "frame"]),
    tool("list_characters", "List local characters, states, directions and editable layers.", {}, []),
    tool("new_character", "Create a blank character with an Idle state in Characters.", {
        "character": LABEL, "size": {"type": "integer", "minimum": 8, "maximum": 128},
        "directions": {"enum": [1, 4, 8]}, "count": {"type": "integer", "minimum": 1, "maximum": 32},
    }, ["character"]),
    tool("open_character", "Open a linked layer for edit_frame. A new animation requires count. A new layer "
         "requires addLayer. One row, columns equal frame count. Select a direction from list_characters.",
         {**TARGET, "count": {"type": "integer", "minimum": 1, "maximum": 32}, "addLayer": {"type": "boolean"}},
         ["character", "animation"]),
    tool("look_at_character", "Inspect a composited strip, timing, events, hitboxes and alignment warnings.",
         TARGET, ["character", "animation"]),
]


def handle(action):
    def run(editor: Editor, given: dict) -> Shown:
        result = editor.ask({**given, "do": action, "agent": editor.agent})
        if action == "characterLayer":
            return title(result) + f" One row of {result['columns']} frames.", [image_of(result["png"])]

        preview = result.pop("composite", None)
        return json.dumps(result), [image_of(preview)] if preview else []

    return run


HANDLERS = {"find_character_vfx": handle("characterEffects"), "attach_character_vfx": handle("characterAttach"),
            "list_characters": handle("characterList"), "new_character": handle("characterNew"),
            "open_character": handle("characterLayer"), "look_at_character": handle("characterPreview")}
