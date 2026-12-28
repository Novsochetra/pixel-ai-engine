from collections import Counter

from PIL import Image

from scene_checker.boxes import Box, joined
from scene_checker.checks.art import art_in
from scene_checker.checks.pixels import turned
from scene_checker.marks import Mark, mark_on
from scene_checker.scan import Scan

BAND = 24
# Shorter repeats are planks, posts and bricks; longer ones no player sees at once.
SHORTEST = 12
LONGEST = 200
TIMES = 3
SAME = 0.9
LAGS_TRIED = 6
FEWEST_KINDS = 8
WORDS = "The same piece comes again and again, {times} times in a row. One can see the pattern."


def lines_of(picture: Image.Image, top: int, high: int) -> list[bytes]:
    band = turned(picture.crop((0, top, picture.width, top + high)))
    body, size = band.tobytes(), high * len(band.getbands())

    return [body[at:at + size] for at in range(0, len(body), size)]


def likely_lags(lines: list[bytes]) -> list[int]:
    last: dict[bytes, int] = {}
    gaps: Counter[int] = Counter()
    for at, line in enumerate(lines):
        if line in last and SHORTEST <= at - last[line] <= LONGEST:
            gaps[at - last[line]] += 1
        last[line] = at

    return [lag for lag, _ in gaps.most_common(LAGS_TRIED)]


# Runs where each line is the same as the one a lag further on, but for a few.
def runs(lines: list[bytes], lag: int) -> list[tuple[int, int]]:
    found = []
    start, end, misses = 0, 0, 0
    for at in range(len(lines) - lag):
        if lines[at] == lines[at + lag]:
            if end == start:
                start, misses = at, 0
            end = at + 1
            continue

        misses += 1
        if misses > (1 - SAME) * (at - start + 1):
            found.append((start, end))
            start = end = at + 1

    found.append((start, end))

    return [(left, right + lag) for left, right in found if right - left >= (TIMES - 1) * lag]


def repeated(picture: Image.Image) -> list[tuple[Box, int]]:
    found = []
    for top in range(0, picture.height - BAND + 1, BAND):
        lines = lines_of(picture, top, BAND)
        for lag in likely_lags(lines):
            found += [(Box(left, top, right - left, BAND), (right - left) // lag) for left, right in runs(lines, lag)
                      if len(set(lines[left:left + lag])) >= max(FEWEST_KINDS, lag // 3)]

    boxes = joined([box for box, _ in found], 1)

    return [(box, max(times for one, times in found if box.y <= one.y < box.bottom and box.x <= one.x < box.right))
            for box in boxes]


def find(scan: Scan) -> list[Mark]:
    marks = []
    for art in art_in(scan, "ground", "plain", "full"):
        marks += [mark_on(art.world(box), "repeat", WORDS.format(times=times), zone=art.zone)
                  for box, times in repeated(art.picture)]

    return marks
