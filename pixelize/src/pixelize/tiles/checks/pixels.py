from PIL import Image, ImageChops, ImageFilter

from pixelize.tiles.art import CLEAR
from pixelize.tiles.checks.scene import Scene
from pixelize.tiles.records import Box, Mark
from pixelize.tiles.room.pieces import CELLS

PICTURES = ("kit", "mat", "fill", "fringe", "cover")
COLOURS = "The set has {count} colours, but only {most} are allowed."
HALF_CLEAR = "{count} pixels here are half see-through. A pixel is there or it is not."
LOOSE = "{count} loose single pixels, like dust."
# The game's own soft corner shade is half-clear on purpose.
SOFT = ("innerBL", "innerBR")
# A painting may leave this many by chance.
FEW = 2
# How much lighter or darker than all eight beside it a pixel is that belongs to nothing.
ODD = 120
NEAR = 3


def without_soft(scene: Scene) -> dict[str, Image.Image]:
    pictures = {name: getattr(scene.wear, name) for name in PICTURES if getattr(scene.wear, name)}
    kit, tile = pictures["kit"].copy(), scene.tile
    for row, column, _ in (CELLS[piece] for piece in SOFT):
        kit.paste(CLEAR, (column * tile, row * tile, (column + 1) * tile, (row + 1) * tile))

    return pictures | {"kit": kit}


def colour_marks(scene: Scene, pictures: dict[str, Image.Image]) -> list[Mark]:
    used = {colour[:3] for picture in pictures.values()
            for _, colour in picture.getcolors(picture.width * picture.height) if colour[3]}
    most = scene.settings.colours

    return [Mark("colours", COLOURS.format(count=len(used), most=most))] if len(used) > most else []


def count_of(mask: Image.Image) -> int:
    return mask.width * mask.height - mask.histogram()[0]


def first_of(mask: Image.Image) -> Box:
    y = mask.getbbox()[1]
    x = mask.crop((0, y, mask.width, y + 1)).getbbox()[0]

    return x - NEAR, y - NEAR, x + NEAR + 1, y + NEAR + 1


# One pixel with nothing around it, or one far lighter or darker than all around it.
def loose_in(picture: Image.Image) -> Image.Image:
    solid = picture.getchannel("A").point(lambda value: 255 if value else 0)
    # Pillow's filters leave the border as it is, so the picture gets one of its own.
    framed = Image.new("L", (picture.width + 2, picture.height + 2))
    framed.paste(solid, (1, 1))
    second = framed.filter(ImageFilter.RankFilter(3, 7)).crop((1, 1, picture.width + 1, picture.height + 1))
    alone = ImageChops.subtract(solid, second)

    light, inside = picture.convert("L"), solid.filter(ImageFilter.MinFilter(3))
    over = ImageChops.subtract(light, light.filter(ImageFilter.RankFilter(3, 7)))
    under = ImageChops.subtract(light.filter(ImageFilter.RankFilter(3, 1)), light)
    odd = ImageChops.lighter(over, under).point(lambda value: 255 if value > ODD else 0)

    return ImageChops.lighter(alone, ImageChops.multiply(odd, inside))


def pixels(scene: Scene) -> list[Mark]:
    pictures = without_soft(scene)
    found = colour_marks(scene, pictures)
    for name, picture in pictures.items():
        half = picture.getchannel("A").point(lambda value: 255 if 0 < value < 255 else 0)
        for check, words, mask, most in (("half-clear", HALF_CLEAR, half, 0), ("loose", LOOSE, loose_in(picture), FEW)):
            count = count_of(mask)
            if count > most:
                found.append(scene.mark_of(check, words.format(count=count), name, first_of(mask)))

    return found
