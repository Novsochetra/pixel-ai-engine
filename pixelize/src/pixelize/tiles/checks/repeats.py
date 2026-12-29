from PIL import Image, ImageChops, ImageFilter

from pixelize.tiles.art import turned
from pixelize.tiles.checks.scene import Scene
from pixelize.tiles.records import Box, Mark

AGAIN = "The same stone or mark comes again after only {blocks} blocks."
SEAM = "A seam shows where the {part} comes round and starts again."
# In pixels of a 16 pixel tile. A painted wall comes round after about 13 blocks; sooner than 12 is too soon.
PATCH, NEAREST, FARTHEST = 16, 12, 192
# How little two patches may differ, in percent of how lively they are, and the least lively one that counts.
ALIKE, LIVELY = 15, 6
# A seam is this much sharper than nearly every other step from one column to the next.
SHARPER, NEARLY_ALL = 1.35, 0.95
BEHIND = (255, 0, 255, 255)


def grey(part: Image.Image) -> Image.Image:
    return Image.alpha_composite(Image.new("RGBA", part.size, BEHIND), part).convert("L")


def thinned(picture: Image.Image, patch: int) -> tuple[Image.Image, int]:
    step = patch // 4
    inside = picture.crop((0, patch // 2, picture.width, picture.height - patch // 2))

    return inside.resize((inside.width // step, inside.height // step), Image.Resampling.NEAREST), step


# The two places of the wall most alike at this distance: how alike they are, and where the first one is.
def alike(wall: Image.Image, lively: Image.Image, shift: int, patch: int) -> tuple[float, int, int]:
    apart = ImageChops.difference(wall, ImageChops.offset(wall, -shift, 0)).filter(ImageFilter.BoxBlur((patch - 1) / 2))
    small, step = thinned(apart, patch)
    pairs = zip(small.get_flattened_data(), lively.get_flattened_data(), strict=True)
    least, at = min((far * 100 / life if life else 100, i) for i, (far, life) in enumerate(pairs))

    return least, at % small.width * step, at // small.width * step + patch // 2


def again(scene: Scene) -> list[Mark]:
    if not scene.liveliness:
        return []

    wall, patch = grey(scene.wear.fill), PATCH * scene.unit
    even = wall.filter(ImageFilter.BoxBlur((patch - 1) / 2))
    lively = thinned(ImageChops.difference(wall, even).filter(ImageFilter.BoxBlur((patch - 1) / 2)), patch)[0]
    least_lively = LIVELY * scene.liveliness
    lively = lively.point(lambda life: life if life >= least_lively else 0)
    shifts = range(NEAREST * scene.unit, FARTHEST * scene.unit)
    least, x, y, shift = min((*alike(wall, lively, shift, patch), shift) for shift in shifts)
    if least > ALIKE:
        return []

    words = AGAIN.format(blocks=max(1, round(shift / scene.tile)))
    # Of the two places the later one is the one too many.
    place, near = (x + shift) % wall.width, patch // 2

    return [scene.mark_of("repeat", words, "fill", (place - near, y - near, place + near, y + near))]


# How sharp the step is where a strip comes round, against the steps inside it.
def is_seam(strip: Image.Image) -> bool:
    light = grey(strip)
    apart = ImageChops.difference(light, ImageChops.offset(light, -1, 0)).resize((strip.width, 1), Image.Resampling.BOX)
    *inside, seam = apart.get_flattened_data()

    return seam > sorted(inside)[int(len(inside) * NEARLY_ALL)] * SHARPER


def seams(scene: Scene) -> list[Mark]:
    fill, mat, tile = scene.wear.fill, scene.wear.mat, scene.tile
    near = tile // 2
    strips: list[tuple[str, str, Image.Image, Box]] = [
        ("wall", "fill", fill, (0, fill.height // 2 - tile, near, fill.height // 2 + tile)),
        ("top", "mat", mat.crop((0, tile, mat.width, 2 * tile)), (0, tile, near, 2 * tile)),
        ("underside", "mat", mat.crop((0, 2 * tile, mat.width, 3 * tile)), (0, 2 * tile, near, 3 * tile)),
    ]
    if scene.room.image.height > fill.height:
        # Down the wall comes round too, but only a deep room gets that far.
        strips.append(("wall", "fill", turned(fill), (fill.width // 2 - tile, 0, fill.width // 2 + tile, near)))

    return [scene.mark_of("seam", SEAM.format(part=part), picture, box)
            for part, picture, strip, box in strips if is_seam(strip)]


def repeats(scene: Scene) -> list[Mark]:
    return [*again(scene), *seams(scene)]
