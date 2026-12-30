from pixelize.guest import reviewer_part
from pixelize.mcp import (
         catalog,
         characters,
         colour_sets,
         frame_tools,
         scenes,
         scenes_catalog,
         shared,
         sprite_catalog,
         sprites,
         studio,
         tiles,
         tiles_catalog,
         tools,
         windows,
)

guests = [part for part in map(reviewer_part, ("tool", "scene_tool")) if part]
TOOLS = [*catalog.TOOLS, *studio.TOOLS, *characters.TOOLS,
          *sprite_catalog.TOOLS, *tiles_catalog.TOOLS, *scenes_catalog.TOOLS,
         *colour_sets.TOOLS,
         *(each for part in guests for each in part.TOOLS)]
HANDLERS = {**tools.HANDLERS, **studio.HANDLERS, **characters.HANDLERS,
             **windows.HANDLERS, **frame_tools.HANDLERS,
            **sprites.HANDLERS, **shared.HANDLERS,
            **tiles.HANDLERS, **scenes.HANDLERS, **colour_sets.HANDLERS,
            **{name: act for part in guests for name, act in part.HANDLERS.items()}}
