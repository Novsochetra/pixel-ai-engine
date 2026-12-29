from pixelize.mcp.catalog import AREA, FREE, PALETTE, tool
from pixelize.palettes import FEWEST_COLOURS
from pixelize.tiles.cutting import PAINTINGS
from pixelize.tiles.making import EXTRA_FILES, FILES
from pixelize.tiles.room.edit import NAMES
from pixelize.tiles.settings import KINDS, TILES

SET = {"type": "integer", "description": "The set's number, from list_tile_sets or make_tiles"}
SHARE = {"type": "number", "minimum": 0, "maximum": 2}
PAINTED = {
    "type": "object",
    "properties": {name: {"type": "string"} for name in PAINTINGS},
    "additionalProperties": False,
    "description": "Whole paths of the paintings, all but wall on flat magenta. Best: pattern, one block painted whole "
                   "with its rim, a window and a cover. Or wall and edges (a long top, a long underside, a left and a "
                   "right end). top, underside, left, right: only that piece. cover: grass or snow to lie on top. "
                   "decor: up to a dozen small things to lay over the tiles",
}
SETTINGS = {
    "type": "object",
    "properties": {
        "kind": {"enum": list(KINDS), "description": "stone is cut along its joints, earth along a winding line"},
        "tile": {"enum": list(TILES)},
        "colours": {"type": "integer", "minimum": FEWEST_COLOURS, "description": "For all pieces together"},
        "palette": {**PALETTE, "description": PALETTE["description"] + ". Choose it before single pixels are mended: a "
                    "set made again with other colours loses them"}, "free": FREE,
        "middle_dark": {**SHARE, "maximum": 1, "description": "How dark and calm the middle of a painted wall is"},
        "wall_grey": SHARE, "wall_light": SHARE, "edge_grey": SHARE, "edge_light": SHARE,
        "wall_from": {"type": "integer", "description": "The wall is cut from this painted row on"},
        "shade": {"type": ["string", "null"], "description": "#rrggbb of the soft shade in corners"},
        "back": {"type": ["string", "null"], "description": "#rrggbb a wall at the back is mixed with"},
        "turned": {"type": "object", "description": 'A piece made from another one turned round: {"right": "left"}'},
        "ends": {"type": ["array", "null"], "items": {"type": "integer"}},
    },
    "additionalProperties": False,
    "description": "Those left out stay as they are",
}
BLOCKS = {
    "type": "array",
    "items": {"type": "object", "required": ["block", "area"], "properties": {
        "block": {"enum": list(NAMES), "description": "bare is ground without its cover; hole is a darker wall "
                  "behind"},
        "area": {**AREA, "description": "[first column, first row, last column, last row]. A row is half a tile"}}},
}
PLACE = {
    "type": "object", "required": ["piece", "x", "y"], "properties": {
        "piece": {"type": "integer", "minimum": 1},
        "x": {"type": "integer"},
        "y": {"type": "integer"},
        "mirrored": {"type": "boolean"}},
    "description": "A decor piece, and where its upper left corner goes in room pixels",
}

TOOLS = [
    tool("list_tile_sets", "List the tile sets, with their marks, the user's open notes, and whether the user said "
         "yes.",
         {}, []),
    tool("tile_painting_words", "The words to ask ChatGPT or Krea with for a ground block that can be cut into tiles, "
         "and for decor.", {
             "material": {"type": "string", "description": "What the ground is made of, in one sentence"},
             "cover": {"type": "string", "description": "What lies on top, in one sentence; grass if left out"},
         }, []),
    tool("make_tiles", "Make a full tile set from paintings, and see it in the test room. With set, make that one "
         "again with other settings or other paintings; that takes back the user's yes. The user watches each step.",
         {"name": {"type": "string"}, "set": SET, "paintings": PAINTED, "settings": SETTINGS}, []),
    tool("look_at_tiles", "See a set: its test room with the marks and notes, or one area of it, or another step.", {
        "set": SET,
        "area": {**AREA, "description": "[left, top, right, bottom] of the room, in pixels"},
        "step": {"enum": ["room", "tiles", "pixels", "pieces"]},
    }, ["set"]),
    tool("open_tiles", "Open a picture of a tile set in the editor to mend single pixels with draw, while the user can "
         "draw on it too. A pixel changes in every tile that shows it and in the room, at once, and stays when the set "
         "is made again. It takes the user's yes back. Make the tiles again from a better painting when more than a "
         "few spots are wrong.", {
             "set": SET,
             "picture": {"enum": ["room", *FILES, *EXTRA_FILES, "decor", "pixels"], "description": "room if left out: "
                         "draw where you see the fault. pixels has every painted piece once"},
         }, ["set"]),
    tool("change_tile_room", "Lay blocks in a set's test room, or bring the first room back, and see it.",
         {"set": SET, "strokes": BLOCKS, "reset": {"type": "boolean"},
          "as_game": {"type": "boolean", "description": "True: as the game lays it today, with no corner stones"}},
         ["set"]),
    tool("place_decor", "Lay a decor piece over the tiles, take one away by its number, or clear them all.",
         {"set": SET, "add": PLACE, "remove": {"type": "integer"}, "clear": {"type": "boolean"}}, ["set"]),
    tool("answer_tile_note", "Answer a note the user wrote on a set, once its spot is mended.", {
        "set": SET, "note": {"type": "integer"}, "answer": {"type": "string"},
        "done": {"type": "boolean", "description": "False while it is not mended yet"},
    }, ["set", "note", "answer"]),
    tool("export_tiles", "Write a set's files, named as the game reads them, into a folder. It replaces no file unless "
         "told to, and says when the user has not said yes yet.", {
             "set": SET,
             "folder": {"type": "string", "description": "The whole path of a folder"},
             "overwrite": {"type": "boolean", "description": "Replace files; only when the user agreed"},
         }, ["set", "folder"]),
]
