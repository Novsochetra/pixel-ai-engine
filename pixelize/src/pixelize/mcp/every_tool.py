from pixelize.guest import reviewer_part
from pixelize.mcp import catalog, colour_sets, scenes, scenes_catalog, tiles, tiles_catalog, tools

guests = [part for part in map(reviewer_part, ("tool", "scene_tool")) if part]
TOOLS = [*catalog.TOOLS, *tiles_catalog.TOOLS, *scenes_catalog.TOOLS, *colour_sets.TOOLS,
         *(each for part in guests for each in part.TOOLS)]
HANDLERS = {**tools.HANDLERS, **tiles.HANDLERS, **scenes.HANDLERS, **colour_sets.HANDLERS,
            **{name: act for part in guests for name, act in part.HANDLERS.items()}}
