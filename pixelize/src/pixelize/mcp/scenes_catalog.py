from pixelize.mcp.catalog import AREA, FREE, PALETTE, POINT, tool
from pixelize.palettes import FEWEST_COLOURS
from pixelize.scenes.edits.every import FOR_AGENTS
from pixelize.scenes.edits.ways import FASTEST

WHOLE, TEXT, YES = {"type": "integer"}, {"type": "string"}, {"type": "boolean"}
SCENE = {"type": "integer", "description": "The scene's number, from list_scenes or new_scene"}
SIZES = {"width": WHOLE, "height": WHOLE,
         "frame_width": {"type": "integer", "description": "The game's screen, such as 384 by 216"},
         "frame_height": WHOLE}
EDIT = {
    "type": "object", "required": ["do"], "additionalProperties": False,
    "properties": {
        "do": {"enum": FOR_AGENTS},
        "layers": {"type": "array", "items": WHOLE, "description": "Numbers of layers. A group's number stands for all "
                   "of the group"},
        "unique": {"type": "boolean", "description": "Add a separate picture even if identical art already exists."},
        "path": {"type": "string", "description": "add, swap, paint: the whole path of a picture file"},
        "cut": {**AREA, "description": "add, swap, paint: only this part of the file, such as one piece of a sheet: "
                "[left, top, right, bottom], both ends included"},
        "picture": {"type": "integer", "description": "add, swap: a picture already in the scene, in place of a path. "
                    "paint, pixelize: the picture to change, on every layer that shows it"},
        "places": {"type": "array", "items": POINT, "description": "add: the upper left corner of each layer, so one "
                   "edit lays a whole row of the same piece"},
        "name": {"type": "string", "description": "add, set, group, mark, canvas: its name"},
        "by": {**POINT, "description": "move, copy: [right, down] in pixels"},
        "x": {"type": "integer", "description": "set: place one layer. mark: where it is; canvas has no x"},
        "y": WHOLE,
        "hidden": YES, "locked": YES, "mirrored": YES,
        "guide": {"type": "boolean", "description": "set, add: only to judge sizes by, such as the hero, and never "
                  "exported"},
        "speed": {"type": "number", "minimum": 0, "maximum": FASTEST, "description": "set, add: how fast it goes by "
                  "when the game's screen moves. 1 with the ground, 0.13 far trees, 0.03 sky, 1.2 plants in front"},
        "start": {"type": "integer", "description": "set, add: where the screen's left edge is when the layer lies "
                  "just as laid here, so where its zone begins. It shows until the next start. 0 if left out"},
        "repeated": {"type": "boolean", "description": "set, add: the picture goes on sideways, so lay a far "
                     "strip once"},
        "to": {"enum": ["front", "back", "forward", "backward"], "description": "order, add: forward and backward pass "
               "the next one it touches"},
        "in_front_of": {"type": "integer", "description": "order, add: a layer or group"},
        "behind": {"type": "integer", "description": "order, add: a layer or group"},
        "into": {"type": ["integer", "null"], "description": "order, add: a group to put it in, or null for none"},
        **SIZES, "folder": TEXT, "frame_x": WHOLE, "frame_y": WHOLE, "frame_shown": YES,
        "mark": {"type": "integer", "description": "mark, remove_mark: a mark that is there; left out, mark makes one"},
        "note": WHOLE, "answer": {"type": "string", "description": "answer_note: what you did"}, "done": YES,
        "words": {"type": "string", "description": "note: what looks wrong"}, "fix": TEXT,
        "box": {**AREA, "description": "note: [left, top, right, bottom] in the scene"},
        "scroll": {"type": "integer", "description": "note: where the screen's left edge was, for a fault seen with "
                   "scroll"},
        "colours": {"type": "integer", "minimum": FEWEST_COLOURS, "maximum": 256}, "palette": PALETTE, "free": FREE,
        "clear_background": YES,
    },
}
EDITS_HELP = """Change a scene, and see the changed part. The edits of one call are one undo step: all happen or none.
add lays pictures. swap shows another picture on layers, on the same foot. separate gives layers a copy of their
picture, to change it without the others. paint puts a file in a picture's place. pixelize makes a painting pixel art
(colours, palette, free, width, clear_background). recolour puts finished art of the layers on one colour set
(palette, free) and moves no pixel: do it when a zone uses too many colours.
set changes name, x, y, hidden, locked, mirrored, guide, and
how it scrolls: speed, start, repeated. Give every far and front layer its speed, then look with scroll.
move, copy, remove. order changes what is in front: to, in_front_of, behind or into. group, ungroup.
canvas changes the scene's name, folder, size and the game's screen (frame_). mark names a place along the scene, such
as where a zone begins. note says what looks wrong at a box, answer_note answers one and marks it done, and remove_note
takes your own away.
Others may work on the scene at the same time: change only your own part, and leave locked layers locked unless the
user agreed."""

TOOLS = [
    tool("list_scenes", "List the scenes, with their folders and sizes. A scene is a canvas where real game art is "
         "laid in layers, to design a zone or a whole mission before it goes into a game. The user sees it "
         "live.", {}, []),
    tool("new_scene", "Make an empty scene. It can hold one zone or a whole mission in one wide canvas.",
         {"name": TEXT, "folder": {"type": "string", "description": "Such as the game and mission it belongs to"},
          **SIZES},
         ["name"]),
    tool("look_at_scene", "See a scene, or one area of it enlarged with rulers, with the numbers and places of its "
         "layers, its groups, marks and open notes. The yellow box is the game's screen. Judge what you see: floating "
         "things, wrong sizes beside the hero, cut edges, seams, repeats, mixed pixel sizes.", {
             "scene": SCENE,
             "area": {**AREA, "description": "[left, top, right, bottom] in the scene. All of it if left out"},
             "only": {"type": "array", "items": WHOLE, "description": "Show only these layers or groups, hidden "
                      "ones too"},
             "frame": {"type": "boolean", "description": "False: without the box of the game's screen"},
             "scroll": {"type": "integer", "description": "In place of area: the game's screen with its left edge "
                        "there, each layer moved by its own speed, as in the game. Look at a few places along the "
                        "scene: gaps and bad overlaps show only so"},
         }, ["scene"]),
    tool("change_scene", EDITS_HELP, {"scene": SCENE, "edits": {"type": "array", "items": EDIT, "minItems": 1}},
         ["scene", "edits"]),
    tool("open_scene_picture", "Open the picture of a layer in the editor, to mend its pixels with draw while the user "
         "watches. Each change shows at once on every layer with that picture; use separate first to change only one.",
         {"scene": SCENE, "layer": WHOLE}, ["scene", "layer"]),
    tool("undo_scene", "Take back your last change to a scene, or bring it back with redo. Others' changes stay.",
         {"scene": SCENE, "redo": YES}, ["scene"]),
    tool("export_scene", "Write a scene into a folder for the game: scene.json with every layer's place from the back "
         "to the front, the pictures, and scene.png of it all. Guides and hidden layers are left out. It replaces "
         "no file unless told to.", {
             "scene": SCENE, "folder": {"type": "string", "description": "The whole path of a folder"},
             "overwrite": {"type": "boolean", "description": "Replace files; only when the user agreed"},
         }, ["scene", "folder"]),
    tool("remove_scene", "Remove a scene you made yourself. It cannot come back.", {"scene": SCENE}, ["scene"]),
]
