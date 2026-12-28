from PIL import Image

from pixelize.mcp.editor import Editor, Problem, Shown, image_of, title
from pixelize.mcp.letters import letters_text, palette_text
from pixelize.mcp.preview import Box, close_up, repeated, whole_box, zoom_for

LARGEST_TILE = 512


def area_in(image: Image.Image, area: list[int] | None) -> Box:
    if area is None:
        return whole_box(image)

    left, top, right, bottom = area
    box = (max(0, left), max(0, top), min(image.width, right + 1), min(image.height, bottom + 1))
    if box[0] >= box[2] or box[1] >= box[3]:
        raise Problem(f"That area is outside the picture of {image.width}x{image.height}.")

    return box


def seams(part: Image.Image) -> Shown:
    width, height = part.size
    if max(width, height) > LARGEST_TILE:
        raise Problem(f"Too big to show repeated: give an area of at most {LARGEST_TILE}x{LARGEST_TILE}.")

    tiles = repeated(part)
    text = f"Repeated 3 by 3. The seams are at x {width} and {width * 2}, and at y {height} and {height * 2}."

    return text, [close_up(tiles, whole_box(tiles), zoom_for(whole_box(tiles)))]


def look(editor: Editor, given: dict) -> Shown:
    answer = editor.ask({"do": "read", "picture": given["picture"], "agent": editor.agent, "does": "looks here",
                         "area": given.get("area")})
    image = image_of(answer["png"])
    box = area_in(image, given.get("area"))
    part = image.crop(box)
    text = f"{title(answer)} {palette_text(part)}"
    if given.get("letters"):
        text += "\n" + letters_text(part, box[0], box[1])

    if given.get("tiled"):
        seam_text, shown = seams(part)

        return f"{text}\n{seam_text}", shown

    return text, [close_up(image, box, zoom_for(box))]
