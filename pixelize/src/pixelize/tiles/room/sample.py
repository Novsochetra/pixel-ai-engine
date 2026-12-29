from PIL import Image

from pixelize.tiles.room.draw import draw_room
from pixelize.tiles.room.grid import AIR
from pixelize.tiles.room.wear import Wear

# Three blocks wide and three tall, with air around for what stands out: its corners, its edges and its middle.
WIDE, TALL = 3, 6
OVER, BESIDE = 2, 1


def sample(wear: Wear, block: str) -> Image.Image:
    clear, solid = AIR * (WIDE + 2 * BESIDE), AIR * BESIDE + block * WIDE + AIR * BESIDE
    room = draw_room(wear, [clear] * OVER + [solid] * TALL + [clear] * OVER)

    return room.image.crop(room.image.getbbox())
