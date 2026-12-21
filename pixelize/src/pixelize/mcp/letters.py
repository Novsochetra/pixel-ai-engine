import string
from collections import Counter

from PIL import Image

LETTERS = string.ascii_letters + string.digits
MOST_PIXELS = 6400
PALETTE_SHOWN = 64


def hex_of(pixel: tuple) -> str:
    return "#{:02x}{:02x}{:02x}".format(*pixel[:3])


def colour_counts(image: Image.Image) -> Counter:
    return Counter(hex_of(pixel) for pixel in image.get_flattened_data() if pixel[3])


def palette_text(image: Image.Image) -> str:
    counts = colour_counts(image).most_common()
    shown = ", ".join(f"{colour} x{count}" for colour, count in counts[:PALETTE_SHOWN])
    more = f", and {len(counts) - PALETTE_SHOWN} more" if len(counts) > PALETTE_SHOWN else ""

    return f"{len(counts)} colours, most used first: {shown}{more}"


# The same letters the stamp step takes, so an area can be read, changed and stamped back.
def letters_text(image: Image.Image, left: int, top: int) -> str:
    colours = [colour for colour, _ in colour_counts(image).most_common()]
    if image.width * image.height > MOST_PIXELS or len(colours) > len(LETTERS):
        return (f"Too much for letters: ask for an area of at most {MOST_PIXELS} pixels "
                f"and {len(LETTERS)} colours.")

    names = dict(zip(colours, LETTERS, strict=False))
    pixels = [names[hex_of(pixel)] if pixel[3] else "_" for pixel in image.get_flattened_data()]
    rows = ["".join(pixels[start:start + image.width]) for start in range(0, len(pixels), image.width)]
    key = ", ".join(f"{letter}={colour}" for colour, letter in names.items())
    lines = "\n".join(f"y{top + row}: {text}" for row, text in enumerate(rows))

    return f"Letters from x{left}, one per pixel. _ is clear, {key}\n{lines}"
