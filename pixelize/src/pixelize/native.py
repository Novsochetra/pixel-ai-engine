from PIL import Image, ImageChops

# A model's picture and a photo hold thousands of colours; finished pixel art holds a palette.
MOST_COLOURS = 256
CLEAR_STEP = 32
# Of all clear steps along rows and columns, the share made by details one pixel wide. Finished
# sprites had 0.13 to 0.43, a model's enlarged pixels saved with 256 colours at most 0.05.
DETAIL_SHARE = 0.09
# Fire and dust are broad shapes with few such details: the game's had 0.023 or more, and enlarged
# sprites none. Few colours on clear tell them from a model's picture, which has soft edges.
EFFECT_COLOURS = 64
EFFECT_DETAIL_SHARE = 0.02


def clear_steps(image: Image.Image) -> int:
    return sum(image.histogram()[CLEAR_STEP:])


def details_and_steps(light: Image.Image) -> tuple[int, int]:
    width, height = light.size
    before, here, after = (light.crop((start, 0, width - 2 + start, height)) for start in range(3))
    brighter = ImageChops.darker(ImageChops.subtract(here, before), ImageChops.subtract(here, after))
    darker = ImageChops.darker(ImageChops.subtract(before, here), ImageChops.subtract(after, here))

    return clear_steps(ImageChops.lighter(brighter, darker)), clear_steps(ImageChops.difference(before, here))


def is_cut_out_in_few_colours(image: Image.Image) -> bool:
    drawn = image.convert("RGBA")

    return drawn.getchannel("A").getextrema()[0] == 0 and drawn.getcolors(EFFECT_COLOURS) is not None


# Finished pixel art is already one colour per pixel. Its shapes repeat too, so without this check
# the repeat was taken for enlarged pixels, and opening a finished sprite shrank it.
def is_finished(image: Image.Image) -> bool:
    if min(image.size) < 3 or image.convert("RGB").getcolors(MOST_COLOURS) is None:
        return False

    light = image.convert("RGB").convert("L")
    across = details_and_steps(light)
    down = details_and_steps(light.transpose(Image.Transpose.TRANSPOSE))
    steps = across[1] + down[1]

    needed = EFFECT_DETAIL_SHARE if is_cut_out_in_few_colours(image) else DETAIL_SHARE

    return steps > 0 and (across[0] + down[0]) / steps >= needed
