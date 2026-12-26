from PIL import Image, ImageDraw

from pixelize.mcp.editor import Editor, Problem, Shown, image_of, title
from pixelize.mcp.preview import INK, PAPER, checkerboard

WIDEST = 1536
LARGEST_ZOOM = 6
MARGIN = 2
GAP = 8
LABEL = 16
GROUND = (80, 200, 255)

Box = tuple[int, int, int, int]


def strip_for(answer: dict, row: int | None) -> dict:
    strips = answer["strips"]
    strip = strips[0] if row is None else next((strip for strip in strips if strip["row"] == row - 1), None)
    if strip is None:
        drawn = ", ".join(str(strip["row"] + 1) for strip in strips)
        raise Problem(f"Nothing is drawn in row {row}. The rows with frames are {drawn}.")

    return strip


def drawn_box(frame: Image.Image) -> Box | None:
    return frame.getchannel("A").getbbox()


# In the frame's own pixels, so the same place in two frames has the same numbers.
def frame_text(number: int, cell: list[int], box: Box | None) -> str:
    x, y, width, height = cell
    area = f"Frame {number}, area [{x}, {y}, {x + width - 1}, {y + height - 1}]"
    if box is None:
        return f"{area}: empty"

    left, top, right, bottom = box

    return f"{area}: left {left}, right {right - 1}, top {top}, bottom {bottom - 1}"


# Every frame is cut to the same part, so they are shown bigger and a jump still shows.
def shared_part(size: tuple[int, int], boxes: list[Box | None]) -> Box:
    drawn = [box for box in boxes if box] or [(0, 0, *size)]
    left, top = (max(0, min(box[side] for box in drawn) - MARGIN) for side in (0, 1))
    right, bottom = (min(size[side], max(box[side + 2] for box in drawn) + MARGIN) for side in (0, 1))

    return left, top, right, bottom


def zoom_for_row(width: int, count: int) -> float:
    room = (WIDEST / count - GAP) / width

    return min(LARGEST_ZOOM, int(room)) if room >= 1 else room


def side_by_side(frames: list[Image.Image], ground: int) -> Image.Image:
    zoom = zoom_for_row(frames[0].width, len(frames))
    width, height = (max(1, round(side * zoom)) for side in frames[0].size)
    canvas = Image.new("RGB", (len(frames) * (width + GAP), height + LABEL), PAPER)
    draw = ImageDraw.Draw(canvas)
    for index, frame in enumerate(frames):
        left = index * (width + GAP)
        big = frame.resize((width, height), Image.NEAREST if zoom >= 1 else Image.BOX)
        canvas.paste(checkerboard((width, height), max(1, int(zoom))), (left, LABEL))
        canvas.paste(big, (left, LABEL), big)
        draw.text((left + 2, 2), str(index + 1), INK)

    line = LABEL + min(height - 1, round((ground + 1) * zoom))
    draw.line((0, line, canvas.width, line), GROUND)

    return canvas


def frames(editor: Editor, given: dict) -> Shown:
    if ("columns" in given) != ("rows" in given):
        raise Problem("Give columns and rows together.")

    asked = {name: given[name] for name in ("columns", "rows", "row") if name in given}
    answer = editor.ask({"do": "frames", "picture": given["picture"], **asked})
    strip = strip_for(answer, given.get("row"))
    image = image_of(answer["png"])
    pictures = [image.crop((x, y, x + width, y + height)) for x, y, width, height in strip["frames"]]

    boxes = [drawn_box(picture) for picture in pictures]
    ground = max((box[3] - 1 for box in boxes if box), default=0)
    rows = ", ".join(f"row {strip['row'] + 1} has {len(strip['frames'])}" for strip in answer["strips"])
    part = shared_part(pictures[0].size, boxes)
    lines = [f"{title(answer)} {answer['columns']} columns, {answer['rows']} rows: {rows}.",
             f"Row {strip['row'] + 1}, the blue line on the lowest pixel of the row ({ground}):",
             *(frame_text(number, *parts) for number, parts in enumerate(zip(strip["frames"], boxes, strict=True), 1))]

    return "\n".join(lines), [side_by_side([picture.crop(part) for picture in pictures], ground - part[1])]
