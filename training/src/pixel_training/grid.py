import cmath
import math
from dataclasses import dataclass

from PIL import Image, ImageChops

# A model rarely draws its pixels at exactly the size asked, so the search spans half to twice it.
SMALLEST_SHARE = 0.5
LARGEST_SHARE = 2.0
SMALLEST_CELL = 2.0
COARSE_STEP = 0.05
FINE_STEP = 0.002
# Half or a third of the true size lines up with every edge as well as the size itself does, so a
# whole multiple of the best size that scores this share of it is the grid instead.
STRONG_SHARE = 0.9
MULTIPLES = (3, 2)
# Below this, edges repeat at no size: the picture has no pixel grid, and the caller snaps without one.
LEAST_SCORE = 0.2
# Steps weaker than this share of the strongest are noise, and only slow the search down.
FAINTEST_EDGE = 0.02


@dataclass(frozen=True)
class Axis:
    size: float
    start: float

    def cells(self, length: int) -> int:
        return int((length - self.start) // self.size)


@dataclass(frozen=True)
class Grid:
    x: Axis
    y: Axis


def edge_profile(image: Image.Image, rows: bool = False) -> list[float]:
    rgb = image.convert("RGB")
    if rows:
        rgb = rgb.transpose(Image.Transpose.TRANSPOSE)

    width, height = rgb.size
    steps = ImageChops.difference(rgb.crop((1, 0, width, height)), rgb.crop((0, 0, width - 1, height)))
    # Squared, so the hard steps between the art's pixels outweigh soft blur and noise.
    strength = steps.convert("L").point(lambda value: value * value // 255).convert("F")

    return list(strength.resize((width - 1, 1), Image.Resampling.BOX).get_flattened_data())


def alignment(edges: list[tuple[int, float]], size: float) -> complex:
    total = sum(weight for _, weight in edges)

    return sum(weight * cmath.exp(2j * math.pi * position / size) for position, weight in edges) / total


def score(edges: list[tuple[int, float]], size: float) -> float:
    return abs(alignment(edges, size))


def refined(edges: list[tuple[int, float]], rough: float) -> float:
    count = int(2 * COARSE_STEP / FINE_STEP) + 1
    sizes = [rough - COARSE_STEP + step * FINE_STEP for step in range(count)]

    return max(sizes, key=lambda size: score(edges, size))


def best_size(edges: list[tuple[int, float]], smallest: float, largest: float) -> float | None:
    count = int((largest - smallest) / COARSE_STEP) + 1
    rough = max((smallest + step * COARSE_STEP for step in range(count)), key=lambda size: score(edges, size))
    if score(edges, rough) < LEAST_SCORE:
        return None

    size = refined(edges, rough)
    while True:
        bigger = [refined(edges, size * multiple) for multiple in MULTIPLES if size * multiple <= largest]
        bigger = [candidate for candidate in bigger if score(edges, candidate) >= STRONG_SHARE * score(edges, size)]
        if not bigger:
            return size

        size = bigger[0]


def find_axis(profile: list[float], expected: float) -> Axis | None:
    strongest = max(profile, default=0)
    # A step at index i lies between pixels i and i + 1, so a cell starts at i + 1.
    edges = [(index + 1, weight) for index, weight in enumerate(profile) if weight > FAINTEST_EDGE * strongest]
    if not edges:
        return None

    size = best_size(edges, max(SMALLEST_CELL, expected * SMALLEST_SHARE), expected * LARGEST_SHARE)
    if size is None:
        return None

    start = (cmath.phase(alignment(edges, size)) / (2 * math.pi) * size) % size

    # A grid that starts at the picture's edge often reads as a whisker before the next cell.
    return Axis(size, 0.0 if size - start < 1 else start)


def find_grid(image: Image.Image, cells: int) -> Grid | None:
    x = find_axis(edge_profile(image), image.width / cells)
    y = find_axis(edge_profile(image, rows=True), image.height / cells)

    return Grid(x, y) if x and y else None
