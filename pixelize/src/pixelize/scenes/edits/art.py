import re
from urllib.parse import urlencode

from PIL import Image

from pixelize.app.agents import LONGEST_NOTE, words
from pixelize.app.api import Refused, read_settings
from pixelize.convert import pixelize
from pixelize.scenes.edits.layers import flags_in, set_layers
from pixelize.scenes.edits.placing import order
from pixelize.scenes.edits.ways import scroll_in
from pixelize.scenes.edits.work import Work, name_in, spot
from pixelize.scenes.order import lay, siblings
from pixelize.scenes.pictures import keep_drawn, read_png
from pixelize.scenes.records import LAYERS, PICTURES, SCROLL

MOST_PLACES = 500
CLEAR = "clear"
COLOUR = re.compile(r"#[0-9a-f]{6}")
WHERE = ("into", "in_front_of", "behind", "to")


# The same art twice is one picture, so a mended pixel is mended everywhere it lies.
def picture_for(work: Work, given: dict) -> int:
    if "picture" in given:
        work.row(PICTURES, given["picture"])

        return given["picture"]

    drawn = keep_drawn(read_png(given.get("png")), work.keep)
    known = next((number for number, row in work.tables[PICTURES].items() if row["look"] == drawn.look), None)
    source = words(given.get("source"), LONGEST_NOTE)

    if known and not given.get("unique"):
        return known

    return work.add(PICTURES, {"name": name_in(given, "Picture"), "source": source, **drawn.row()})


def places_in(given: dict) -> list[tuple[int, int]]:
    places = given.get("places")
    if not isinstance(places, list) or not 0 < len(places) <= MOST_PLACES:
        raise Refused(f"places holds 1 to {MOST_PLACES} upper left corners, each [x, y].")

    return [spot(place, "Each place") for place in places]


def add(work: Work, given: dict) -> None:
    picture, places = picture_for(work, given), places_in(given)
    name = name_in(given, work.tables[PICTURES][picture]["name"])
    row = {"name": name, "picture": picture, "group": None, "z": 0.0, "is_hidden": False, "is_locked": False,
           "is_mirrored": False, "is_guide": False, **SCROLL, **flags_in(given), **scroll_in(given)}
    is_locked = row.pop("is_locked")
    made = [work.add(LAYERS, {**row, "x": x, "y": y, "is_locked": False}) for x, y in places]
    lay(work.tables, made, None, len(siblings(work.tables, None)) - len(made))
    where = {name: given[name] for name in WHERE if name in given}
    if where:
        order(work, {"layers": made, **where})

    if is_locked:
        set_layers(work, {"layers": made, "locked": True})

    work.made += made


# Things stand on the ground, so a picture of another size keeps the middle of its foot.
def show_instead(work: Work, number: int, picture: int, old: dict) -> None:
    row, new = work.tables[LAYERS][number], work.tables[PICTURES][picture]
    work.change(LAYERS, number, picture=picture, x=row["x"] + (old["width"] - new["width"]) // 2,
                y=row["y"] + old["height"] - new["height"])


def swap(work: Work, given: dict) -> None:
    numbers = work.chosen_layers(given)
    work.check_free(numbers)
    picture = picture_for(work, given)
    for number in numbers:
        show_instead(work, number, picture, work.tables[PICTURES][work.tables[LAYERS][number]["picture"]])


# Layers that show one picture get a copy of it, to draw on without changing the others.
def separate(work: Work, given: dict) -> None:
    numbers = work.chosen_layers(given)
    for picture in dict.fromkeys(work.tables[LAYERS][number]["picture"] for number in numbers):
        own = work.add(PICTURES, dict(work.tables[PICTURES][picture]))
        for number in numbers:
            if work.tables[LAYERS][number]["picture"] == picture:
                work.change(LAYERS, number, picture=own)


def put_pixels(image: Image.Image, pixels: object) -> None:
    if not isinstance(pixels, list):
        raise Refused("pixels holds [x, y, colour] for each pixel.")

    for pixel in pixels:
        x, y, colour = pixel if isinstance(pixel, list) and len(pixel) == 3 else (-1, -1, "")
        is_inside = isinstance(x, int) and isinstance(y, int) and 0 <= x < image.width and 0 <= y < image.height
        if not is_inside or not (colour == CLEAR or COLOUR.fullmatch(str(colour))):
            raise Refused(f"{pixel} is no pixel of this picture.")

        image.putpixel((x, y), (0, 0, 0, 0) if colour == CLEAR else (*bytes.fromhex(colour[1:]), 255))


def show_drawn(work: Work, number: int, image: Image.Image) -> None:
    old = work.row(PICTURES, number)
    work.change(PICTURES, number, **keep_drawn(image, work.keep).row())
    for layer, row in list(work.tables[LAYERS].items()):
        if row["picture"] == number:
            show_instead(work, layer, number, old)


# With pixels, only those change, so two can draw on one picture. With a png, all of it does, size too.
def paint(work: Work, given: dict) -> None:
    number = given.get("picture")
    look = work.row(PICTURES, number)["look"]
    if "png" in given:
        image = read_png(given["png"])
    else:
        image = work.open_look(look)
        put_pixels(image, given.get("pixels"))

    show_drawn(work, number, image)


def make_pixel_art(work: Work, given: dict) -> None:
    number = given.get("picture")
    image = work.open_look(work.row(PICTURES, number)["look"])
    fields = {"background": "clear" if given.get("clear_background") else "keep"}
    fields |= {name: str(given[name]) for name in ("palette", "colours", "free", "width") if name in given}

    show_drawn(work, number, pixelize(image, read_settings(urlencode(fields), work.own)).image)
