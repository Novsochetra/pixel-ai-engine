import argparse
import os
from dataclasses import replace
from pathlib import Path

from PIL import Image, UnidentifiedImageError

from pixelize.convert import DEFAULT_COLOURS, DEFAULT_WIDTH, Options, Pixelized
from pixelize.home import home
from pixelize.own_palettes import FOLDER, OwnPalettes, codes_in
from pixelize.palettes import FEWEST_COLOURS, NO_PALETTE, PALETTES, Colours
from pixelize.report import PORT
from pixelize.watched import pixelize

MOST_COLOURS = 256
MOST_FREE = 32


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


# A classic palette by its name, a set kept by the editor on this computer, or a file.
def palette(text: str) -> Colours:
    if text == NO_PALETTE or text in PALETTES:
        return Colours(text)

    own = OwnPalettes(home(int(os.environ.get("PIXELIZE_PORT") or PORT)) / FOLDER)
    path = Path(text).expanduser()
    codes = own.codes(text) or (codes_in(path.read_text(errors="replace")) if path.is_file() else None)
    if not codes:
        raise argparse.ArgumentTypeError(f"no such palette, colour set or .hex file. The sets: {own.names()}")

    return Colours(text, own=codes)


DESCRIPTION = "Turn any picture into real pixel art: AI pixel art onto its own pixels, any other picture to a width."


def add_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("pictures", type=Path, nargs="+", help="PNG, JPEG or WebP pictures")
    parser.add_argument("--width", type=positive,
                        help=f"pixels across (default: the picture's own pixels; {DEFAULT_WIDTH} if it has none)")
    parser.add_argument("--colours", type=colour_count, default=DEFAULT_COLOURS,
                        help=f"the most colours, {FEWEST_COLOURS} to {MOST_COLOURS} (default: {DEFAULT_COLOURS})")
    parser.add_argument("--palette", type=palette, default=Colours(NO_PALETTE),
                        help=f"use only these colours: {', '.join(PALETTES)}, a colour set you made in Pixelize, or a "
                             ".hex or .gpl file")
    parser.add_argument("--free", type=int, choices=range(MOST_FREE + 1), default=0, metavar=f"0-{MOST_FREE}",
                        help="with a set or file: how many colours each picture may add that the set has nothing like")
    parser.add_argument("--clear-background", action="store_true",
                        help="make the background that touches the border transparent, for sprites")
    parser.add_argument("--scale", type=positive, default=1, help="also save a copy this many times bigger, to look at")
    parser.add_argument("--out", type=Path, help="folder for the results (default: next to each picture)")


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(prog="pixelize", description=DESCRIPTION)
    add_options(root)

    return root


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


def run(args: argparse.Namespace) -> None:
    options = Options(args.width, replace(args.palette, most=args.colours, free=args.free), args.clear_background)
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)

    for picture in args.pictures:
        result = pixelize(opened(picture), options, picture.stem)
        result.image.save(output_path(picture, args.out))
        if args.scale > 1:
            width, height = result.image.size
            big = result.image.resize((width * args.scale, height * args.scale), Image.NEAREST)
            big.save(output_path(picture, args.out, f"-x{args.scale}"))

        print(f"{describe(picture, result)} -> {output_path(picture, args.out)}")


def main() -> None:
    run(parser().parse_args())
