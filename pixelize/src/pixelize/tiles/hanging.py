from PIL import Image

from pixelize.tiles.art import CLEAR, rows
from pixelize.tiles.painting import box_of, groups


# A fringe down to its lowest tip, without the specks that hold on to nothing.
def hanging(fringe: Image.Image, unit: int) -> Image.Image:
    out = fringe.copy()
    for group in groups(fringe):
        left, top, right, _ = box_of(group)
        if left > 0 and right < fringe.width and top > 5 * unit:
            for point in group:
                out.putpixel(point, CLEAR)

    return rows(out, 0, out.getchannel("A").getbbox()[3])
