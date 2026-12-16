import argparse
from pathlib import Path

from PIL import Image, UnidentifiedImageError

from pixel_training.palettes import FEWEST_COLOURS, NO_PALETTE, PALETTES, Colours
from pixel_training.pixelize import DEFAULT_COLOURS, DEFAULT_WIDTH, Options, Pixelized, pixelize

MOST_COLOURS = 256


def colour_count(text: str) -> int:
    count = int(text)
    if not FEWEST_COLOURS <= count <= MOST_COLOURS:
        raise argparse.ArgumentTypeError(f"give {FEWEST_COLOURS} to {MOST_COLOURS} colours")

    return count


def positive(text: str) -> int:
    number = int(text)
    if number < 1:
        raise argparse.ArgumentTypeError("give a whole number of 1 or more")

    return number


def add_pixelize_parser(commands: argparse._SubParsersAction) -> None:
    pixelize = commands.add_parser("pixelize", help="turn any picture into real pixel art: AI pixel art onto its own "
                                                    "pixels, any other picture to a width you choose")
    pixelize.add_argument("pictures", type=Path, nargs="+", help="PNG, JPEG or WebP pictures")
    pixelize.add_argument("--width", type=positive,
                          help=f"pixels across (default: the picture's own pixels; {DEFAULT_WIDTH} if it has none)")
    pixelize.add_argument("--colours", type=colour_count, default=DEFAULT_COLOURS,
                          help=f"the most colours, {FEWEST_COLOURS} to {MOST_COLOURS} (default: {DEFAULT_COLOURS})")
    pixelize.add_argument("--palette", choices=[NO_PALETTE, *PALETTES], default=NO_PALETTE,
                          help="use only this palette's colours")
    pixelize.add_argument("--clear-background", action="store_true",
                          help="make the background that touches the border transparent, for sprites")
    pixelize.add_argument("--scale", type=positive, default=1,
                          help="also save a copy this many times bigger, to look at")
    pixelize.add_argument("--out", type=Path, help="folder for the results (default: next to each picture)")


def output_path(picture: Path, out: Path | None, suffix: str = "") -> Path:
    return (out or picture.parent) / f"{picture.stem}-pixel{suffix}.png"


def describe(picture: Path, result: Pixelized) -> str:
    width, height = result.image.size
    colours = len({pixel for pixel in result.image.get_flattened_data() if pixel[3]})
    origin = ("no pixels of its own, so made to the width" if result.pixel is None
              else f"onto its own pixels of about {result.pixel:.1f}")

    return f"{picture.name}: {width}x{height} pixels, {colours} colours, {origin}"


def opened(picture: Path) -> Image.Image:
    try:
        return Image.open(picture)
    except FileNotFoundError:
        raise SystemExit(f"{picture} not found.") from None
    except UnidentifiedImageError:
        raise SystemExit(f"{picture} is not a picture (PNG, JPEG or WebP).") from None


def pixelize_command(args: argparse.Namespace) -> None:
    options = Options(args.width, Colours(args.palette, args.colours), args.clear_background)
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)

    for picture in args.pictures:
        result = pixelize(opened(picture), options)
        result.image.save(output_path(picture, args.out))
        if args.scale > 1:
            width, height = result.image.size
            big = result.image.resize((width * args.scale, height * args.scale), Image.NEAREST)
            big.save(output_path(picture, args.out, f"-x{args.scale}"))

        print(f"{describe(picture, result)} -> {output_path(picture, args.out)}")
