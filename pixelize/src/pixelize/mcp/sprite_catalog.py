from pixelize.mcp.catalog import tool

SIDE = {"type": "integer", "minimum": 1, "maximum": 1024}
NAME = {"type": "string", "maxLength": 80}

TOOLS = [
    tool("new_sprite", "Create a layered sprite in Scenes. Its scene number is the sprite number. Add layers with "
         "add_sprite_layer, draw with open_scene_picture, and preview with look_at_scene (frame false).", {
             "name": NAME, "width": SIDE, "height": SIDE,
         }, ["name", "width", "height"]),
    tool("add_sprite_layer", "Add a transparent, full-size layer to a layered sprite. Use change_scene to reorder, "
         "hide or lock layers, and open_scene_picture to edit one layer's pixels.", {
             "sprite": {"type": "integer", "description": "Sprite scene number"},
             "name": NAME,
         }, ["sprite", "name"]),
]
