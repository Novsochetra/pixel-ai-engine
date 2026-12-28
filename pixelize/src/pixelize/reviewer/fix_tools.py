from PIL import Image

from pixelize.mcp.editor import Problem
from pixelize.mcp.letters import letters_text, palette_text
from pixelize.mcp.look import area_in
from pixelize.mcp.preview import changed_pixels, close_up, previews, zoom_for
from pixelize.reviewer.prompt import image_block, png_of, text_block

Shown = tuple[str, list[Image.Image]]


def look(art: Image.Image, given: dict) -> Shown:
    box = area_in(art, given.get("area"))
    part = art.crop(box)
    text = palette_text(part)
    if given.get("letters"):
        text += "\n" + letters_text(part, box[0], box[1])

    return text, [close_up(art, box, zoom_for(box))]


def drawn(before: Image.Image, after: Image.Image) -> Shown:
    count, box = changed_pixels(before, after)
    if box is None:
        return "Nothing changed: the steps drew what was there, or drew outside.", []

    return f"{count} pixels changed, from {box[0]},{box[1]} to {box[2] - 1},{box[3] - 1}.", previews(before, after)


def result(call: dict, text: str, images: list[Image.Image] = (), is_error: bool = False) -> dict:
    content = [text_block(text), *(image_block(png_of(image)) for image in images)]

    return {"type": "tool_result", "tool_use_id": call["id"], "is_error": is_error, "content": content}


# What a tool call of Claude's gave, once the page has drawn its steps, or says why it could not.
def tool_result(call: dict, before: Image.Image, after: Image.Image, error: str) -> dict:
    if error:
        return result(call, error, is_error=True)

    try:
        return result(call, *(drawn(before, after) if call["name"] == "draw" else look(after, call["input"])))
    except (Problem, TypeError, ValueError) as wrong:
        return result(call, f"That did not work: {wrong}", is_error=True)
