from itertools import product

from PIL import Image, ImageChops, ImageStat

from pixelize.tiles.checks.scene import Scene
from pixelize.tiles.records import Box, Mark

SHINE = "Too smooth: one long clean shine on the top, like plastic."
SMOOTH = "Too smooth: a clean patch with only {shades} shades, like plastic."
# In pixels of a 16 pixel tile: the patches it looks at.
TOP_PATCH, WALL_PATCH, STEP = (32, 8), (32, 16), 8
# How much light changes from pixel to pixel in the calmest painted stone.
ROUGH = 3.5
# The longest run of one light a painted top has by chance.
LONGEST = 112
SAME = 3


def roughness(patch: Image.Image) -> float:
    width, height = patch.size
    across = ImageChops.difference(patch.crop((1, 0, width, height)), patch.crop((0, 0, width - 1, height)))
    down = ImageChops.difference(patch.crop((0, 1, width, height)), patch.crop((0, 0, width, height - 1)))

    return (ImageStat.Stat(across).mean[0] + ImageStat.Stat(down).mean[0]) / 2


# The calmest patch of a picture, as how rough it is, how many shades it has and where it is.
def calmest(picture: Image.Image, area: Box, size: tuple[int, int], step: int) -> tuple[float, int, Box] | None:
    (width, height), light, alpha = size, picture.convert("L"), picture.getchannel("A")
    patches = []
    for y, x in product(range(area[1], area[3] - height + 1, step), range(area[0], area[2] - width + 1, step)):
        box = x, y, x + width, y + height
        if alpha.crop(box).getextrema()[0]:
            patches.append((roughness(light.crop(box)), len(picture.crop(box).getcolors(width * height)), box))

    return min(patches, default=None)


def longest_shine(light: Image.Image, area: Box) -> tuple[int, Box]:
    pixels, best = light.load(), (0, area)
    for y in range(area[1], area[3]):
        start = area[0]
        for x in range(area[0] + 1, area[2]):
            if abs(pixels[x, y] - pixels[x - 1, y]) > SAME:
                start = x
            elif x + 1 - start > best[0]:
                best = x + 1 - start, (start, y, x + 1, y + 1)

    return best


def shine_marks(scene: Scene) -> list[Mark]:
    mat, tile, unit = scene.wear.mat, scene.tile, scene.unit
    # The first rows of the walk line are ragged, so they are left out.
    area = 0, tile + 2 * unit, mat.width, 2 * tile
    found = calmest(mat, area, (TOP_PATCH[0] * unit, TOP_PATCH[1] * unit), STEP * unit)
    if found and found[0] < ROUGH / unit:
        return [scene.mark_of("plastic", SHINE, "mat", found[2])]

    count, box = longest_shine(mat.convert("L"), (0, tile, mat.width, tile + tile // 2))

    return [scene.mark_of("plastic", SHINE, "mat", box)] if count >= LONGEST * unit else []


def wall_marks(scene: Scene) -> list[Mark]:
    fill, unit = scene.wear.fill, scene.unit
    found = calmest(fill, (0, 0, *fill.size), (WALL_PATCH[0] * unit, WALL_PATCH[1] * unit), STEP * unit)
    if found and found[0] < ROUGH * scene.liveliness / unit:
        return [scene.mark_of("plastic", SMOOTH.format(shades=found[1]), "fill", found[2])]

    return []


def plastic(scene: Scene) -> list[Mark]:
    return [*shine_marks(scene), *wall_marks(scene)]
