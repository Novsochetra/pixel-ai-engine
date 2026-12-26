from pixelize.guest import reviewer_part
from pixelize.mcp import catalog, tools

reviewer = reviewer_part("tool")
TOOLS = [*catalog.TOOLS, *(reviewer.TOOLS if reviewer else [])]
HANDLERS = {**tools.HANDLERS, **(reviewer.HANDLERS if reviewer else {})}
