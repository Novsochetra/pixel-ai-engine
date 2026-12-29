from PIL import Image

from pixelize.app.api import Refused
from pixelize.tiles.corners import rim_around
from pixelize.tiles.painting import SAMPLE, SMALLEST, groups, is_wide, whole_box
from pixelize.tiles.settings import PAINTED
from pixelize.tiles.whole import OPEN, Box, cut_free

Pictures = dict[str, Image.Image]
# In painted pixels, 64 for a tile: the corners' share of a side, how much of the block an edge is cut from, how
# wide an end is, and how deep the rim lies at most.
CORNER, EDGE, END, RIM = 80, 160, 216, 144


# Only a block with a hole in it shows the ground behind it there.
def is_open_inside(picture: Image.Image, box: Box) -> bool:
    return picture.getpixel(((box[0] + box[2]) // 2, (box[1] + box[3]) // 2))[3] == 0


# A block painted whole, cut like a cake into its corners, its edges and its middle: what lies side by side in the
# tiles was painted side by side. No corner goes into a run, as a run comes round and round.
def block_pieces(block: Image.Image) -> Pictures:
    width, height = block.size
    if min(width, height) < 2 * END:
        raise Refused("The block is too small to cut. Paint it 768 pixels wide and tall.")

    deep = min(width, height) - 2 * RIM
    middle = deep - deep % PAINTED

    places = {
        "top": (CORNER, 0, width - CORNER, EDGE),
        "underside": (CORNER, height - PAINTED, width - CORNER, height),
        "left": (0, 0, END, height - CORNER),
        "right": (width - END, 0, width, height - CORNER),
        "foot-left": (0, height - PAINTED, PAINTED, height),
        "foot-right": (width - PAINTED, height - PAINTED, width, height),
    }

    return {name: cut_free(block, box, OPEN[name]) for name, box in places.items()} | {
        "wall": block.crop((RIM, RIM, RIM + middle, RIM + middle))}


def pattern_pieces(painting: Image.Image) -> Pictures:
    picture = painting.resize((painting.width * 2 // 3, painting.height * 2 // 3), Image.Resampling.BOX)
    large = [group for group in groups(picture, SAMPLE) if len(group) * SAMPLE**2 >= SMALLEST // 2]
    boxes = [whole_box(picture, group) for group in large]
    square = [box for box in boxes if not is_wide(box)]
    blocks = [box for box in square if not is_open_inside(picture, box)]
    if len(blocks) != 1:
        raise Refused(f"The pattern painting must show one whole block with a rim on all four sides, on flat magenta. "
                      f"I see {len(blocks)}.")

    windows = [rim_around(picture.crop(box)) for box in square if is_open_inside(picture, box)]
    covers = [picture.crop(box) for box in boxes if is_wide(box)]
    extra = {name: found[0] for name, found in (("window", windows), ("cover", covers)) if found}

    return block_pieces(picture.crop(blocks[0])) | extra
