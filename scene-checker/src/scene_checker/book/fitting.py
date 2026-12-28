from dataclasses import dataclass

from PIL import Image

from scene_checker.book.store import Page, pages, picture
from scene_checker.boxes import Box

SHADES = 4
SAME_MATERIAL = 0.3
# Half a window at a time finds a part that fits well enough, without trying each pixel.
STRIDE = 2


@dataclass(frozen=True)
class Fit:
    page: Page
    box: Box
    likeness: float


def colour_shares(image: Image.Image) -> list[float]:
    small = image.convert("RGB").resize((48, 48), Image.NEAREST)
    counts = [0] * SHADES ** 3
    step = 256 // SHADES
    for red, green, blue in small.get_flattened_data():
        counts[red // step * SHADES * SHADES + green // step * SHADES + blue // step] += 1

    return [count / (48 * 48) for count in counts]


def likeness(one: list[float], other: list[float]) -> float:
    return sum(min(first, second) for first, second in zip(one, other, strict=True))


def windows(size: tuple[int, int], width: int, height: int) -> list[Box]:
    width, height = min(width, size[0]), min(height, size[1])
    across = {*range(0, size[0] - width + 1, max(1, width // STRIDE)), size[0] - width}
    down = {*range(0, size[1] - height + 1, max(1, height // STRIDE)), size[1] - height}

    return [Box(x, y, width, height) for x in sorted(across) for y in sorted(down)]


def is_left_out(page: Page, left_out: list[str]) -> bool:
    return any(page.source == source or page.source.startswith(f"{source}/") for source in left_out)


def known_pages(kind: str, left_out: list[str]) -> list[Page]:
    return [page for page in pages(kind) if not is_left_out(page, left_out)]


# A good picture of the same material, or else of the most alike colours.
def good_fit(part: Image.Image, material: str, choices: list[Page]) -> Fit | None:
    wanted = colour_shares(part)
    fits = []
    for page in choices:
        image = picture("good", page)
        more = SAME_MATERIAL if material and material == page.material else 0
        for box in windows(image.size, part.width, part.height):
            shown = image.crop((box.x, box.y, box.right, box.bottom))
            fits.append(Fit(page, box, likeness(wanted, colour_shares(shown)) + more))

    return max(fits, key=lambda fit: fit.likeness, default=None)


# The most alike examples, but first one of each fault: four times plastic teaches only plastic.
def examples_for(parts: list[Image.Image], choices: list[Page], most: int) -> list[Page]:
    wanted = [colour_shares(part) for part in parts]

    def fit(page: Page) -> float:
        shares = colour_shares(picture("bad", page))

        return max(likeness(one, shares) for one in wanted)

    ranked = sorted(choices, key=fit, reverse=True)
    seen: set[str] = set()
    first, rest = [], []
    for page in ranked:
        (rest if page.fault in seen else first).append(page)
        seen.add(page.fault)

    return [*first, *rest][:most]
