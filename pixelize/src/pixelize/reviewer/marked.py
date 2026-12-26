from PIL import Image, ImageDraw

from pixelize.mcp.preview import MARGIN, Box, close_up, zoom_for

MARK = (255, 60, 60)
INK = (255, 255, 255)
LABEL = 13


def marked(image: Image.Image, box: Box, places: list[dict]) -> Image.Image:
    zoom = zoom_for(box)
    shown = close_up(image, box, zoom)
    draw = ImageDraw.Draw(shown)
    for number, place in enumerate(places, 1):
        left, top, right, bottom = place["area"]
        x, y = MARGIN + (left - box[0]) * zoom, MARGIN + (top - box[1]) * zoom
        draw.rectangle((x, y, x + (right - left + 1) * zoom, y + (bottom - top + 1) * zoom), outline=MARK, width=2)
        draw.rectangle((x, y - LABEL, x + LABEL, y), fill=MARK)
        draw.text((x + 4, y - LABEL + 1), str(number), INK)

    return shown
