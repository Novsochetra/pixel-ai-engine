from pixelize.guest import reviewer_part
from pixelize.mcp import catalog, tiles, tiles_catalog, tools

reviewer = reviewer_part("tool")
TOOLS = [*catalog.TOOLS, *tiles_catalog.TOOLS, *(reviewer.TOOLS if reviewer else [])]
HANDLERS = {**tools.HANDLERS, **tiles.HANDLERS, **(reviewer.HANDLERS if reviewer else {})}
