from pixelize.guest import reviewer_part
from pixelize.mcp import catalog, scenes, scenes_catalog, tiles, tiles_catalog, tools

guests = [part for part in map(reviewer_part, ("tool", "scene_tool")) if part]
TOOLS = [*catalog.TOOLS, *tiles_catalog.TOOLS, *scenes_catalog.TOOLS,
         *(each for part in guests for each in part.TOOLS)]
HANDLERS = {**tools.HANDLERS, **tiles.HANDLERS, **scenes.HANDLERS,
            **{name: act for part in guests for name, act in part.HANDLERS.items()}}
