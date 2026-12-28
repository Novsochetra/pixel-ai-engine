from PIL import Image, ImageChops

from scene_checker.boxes import Box, joined
from scene_checker.checks.art import art_in
from scene_checker.checks.reason import CannotCheck
from scene_checker.marks import Mark, mark_on
from scene_checker.scan import Scan

# A painted edge breaks its light every few pixels: a crack, a stain, a chip.
LONGEST_CLEAN = 24
BRIGHTER = 14
SAME_LIGHT = 5
THICKEST = 2
SMALL_BREAK = 1
TOGETHER = 9
WORDS = "One long clean line of light. It makes this look like plastic."


# White where a pixel is brighter than what lies just over and just under its thin line.
def bright_line(light: Image.Image) -> Image.Image:
    lines = Image.new("L", light.size)
    for over in range(1, THICKEST + 1):
        under = THICKEST + 1 - over
        above = ImageChops.subtract(light, ImageChops.offset(light, 0, over))
        below = ImageChops.subtract(light, ImageChops.offset(light, 0, -under))
        lines = ImageChops.lighter(lines, ImageChops.darker(above, below))

    return lines.point(lambda value: 255 if value >= BRIGHTER else 0)


def clean_runs(lights: bytes, line: bytes) -> list[tuple[int, int]]:
    runs = []
    start = last = None
    for x, on in enumerate(line):
        if not on:
            continue

        goes_on = last is not None and x - last <= SMALL_BREAK + 1 and abs(lights[x] - lights[last]) <= SAME_LIGHT
        if not goes_on:
            runs.append((start, last))
            start = x
        last = x

    runs.append((start, last))

    return [(start, last + 1) for start, last in runs if start is not None and last + 1 - start >= LONGEST_CLEAN]


def shines(picture: Image.Image) -> list[Box]:
    light = picture.convert("RGB").convert("L")
    line = ImageChops.darker(bright_line(light), picture.getchannel("A").point(lambda value: 255 if value else 0))
    width, height = light.size
    lights, on = light.tobytes(), line.tobytes()
    found = []
    for y in range(THICKEST, height - THICKEST):
        row = slice(y * width, (y + 1) * width)
        found += [Box(left, y, right - left, 1) for left, right in clean_runs(lights[row], on[row])]

    return joined(found, TOGETHER)


def find(scan: Scan) -> list[Mark]:
    if not scan.may_guess:
        raise CannotCheck("Water and light make clean lines too. This needs a picture of only the ground.")

    marks = []
    for art in art_in(scan, "ground", "plain", "full"):
        marks += [mark_on(art.world(box.grown(1)), "plastic", WORDS, zone=art.zone)
                  for box in shines(art.picture)]

    return marks
