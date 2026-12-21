from itertools import pairwise
from statistics import fmean

from PIL import Image, ImageStat

from pixelize.grid import Axis, edge_profile

# An image model's pixels are not all one size: a cell may be this share smaller or larger than the
# typical pixel, and costs this much for straying from it, so cuts follow real edges, not noise.
GIVE = 0.35
STIFFNESS = 4.0
# A step this share of the strongest one is an edge between two pixels; below it, grain a few
# pixels apart pulled the typical size of Krea's pixels from 4.7 down to 4.
EDGE_STEP = 0.15
FEWEST_GAPS = 4
SQUARE_GAP = 0.25
OPAQUE = 128


def even_cuts(length: int, cells: int) -> list[int]:
    return [round(cell * length / cells) for cell in range(cells + 1)]


def axis_cuts(axis: Axis, length: int) -> list[int]:
    return [round(axis.start + cell * axis.size) for cell in range(axis.cells(length) + 1)]


def best_ends(strength: list[float], size: float) -> tuple[list[float], list[int]]:
    smallest, largest = max(1, round(size * (1 - GIVE))), max(2, round(size * (1 + GIVE)))
    best = [float("-inf")] * len(strength)
    back = [0] * len(strength)
    best[0] = 0.0

    for end in range(1, len(strength)):
        # The first cell may be cut short by the picture's edge, so any width up to a pixel starts it.
        if end <= largest:
            best[end], back[end] = strength[end], 0

        for width in range(smallest, min(largest, end) + 1):
            gain = best[end - width] + strength[end] - STIFFNESS * ((width - size) / size) ** 2
            if gain > best[end]:
                best[end], back[end] = gain, end - width

    return best, back


def cut_along(strength: list[float], size: float) -> list[int]:
    best, back = best_ends(strength, size)
    length = len(strength) - 1
    last = max(range(max(1, length - round(size)), length + 1), key=lambda end: best[end])
    cuts = [length, last] if last < length else [length]

    while cuts[-1] > 0:
        cuts.append(back[cuts[-1]])

    return cuts[::-1]


def strengths(profile: list[float]) -> list[float]:
    strongest = max(profile, default=0) or 1.0

    # The picture's own edges are edges of its first and last pixels.
    return [1.0] + [step / strongest for step in profile] + [1.0]


def pixel_gaps(strength: list[float], size: float) -> list[int]:
    steps = [index for index in range(1, len(strength) - 1)
             if strength[index] >= EDGE_STEP and strength[index - 1] <= strength[index] >= strength[index + 1]]

    return [after - before for before, after in pairwise(steps) if
            size * (1 - GIVE) <= after - before <= size * (1 + GIVE)]


def typical_size(gaps: list[int], size: float) -> float:
    # The repeat gives a pixel size near the typical one; the gaps between neighbouring steps that
    # are one pixel apart give it exactly: gaps are whole pixels, so their mean, not their middle one.
    # A size too small splits flat areas into extra pixels.
    return fmean(gaps) if len(gaps) >= FEWEST_GAPS else size


def flexible_cuts(profile: list[float], size: float) -> list[int]:
    # Each cut lands on a colour step between two of the model's pixels, as strong a step as the
    # neighbouring cells allow, so a grid that drifts across the picture is followed, not averaged.
    strength = strengths(profile)
    size = typical_size(pixel_gaps(strength, size), size)

    return trimmed(cut_along(strength, size), size)


def flexible_grid(image: Image.Image, sizes: tuple[float, float]) -> tuple[list[int], list[int]]:
    across, down = strengths(edge_profile(image)), strengths(edge_profile(image, rows=True))
    gaps_across, gaps_down = pixel_gaps(across, sizes[0]), pixel_gaps(down, sizes[1])
    size_across, size_down = typical_size(gaps_across, sizes[0]), typical_size(gaps_down, sizes[1])
    # Pixels are square: when both ways find about the same size, one size from all the gaps keeps
    # the picture's shape, and an axis with few steps of its own (a flat body) borrows the other's.
    if abs(sizes[0] - sizes[1]) <= SQUARE_GAP * min(sizes):
        size_across = size_down = typical_size(gaps_across + gaps_down, min(sizes))

    return trimmed(cut_along(across, size_across), size_across), trimmed(cut_along(down, size_down), size_down)


def trimmed(cuts: list[int], size: float) -> list[int]:
    # A sliver of a pixel at the picture's edge would come out as a pixel of its own.
    if len(cuts) > 2 and cuts[1] - cuts[0] < size / 2:
        cuts = cuts[1:]

    if len(cuts) > 2 and cuts[-1] - cuts[-2] < size / 2:
        cuts = cuts[:-1]

    return cuts


def middle_colour(image: Image.Image, box: tuple[int, int, int, int]) -> tuple:
    # Only the middle half of a cell: its edges carry the blur between it and its neighbours.
    left, top, right, bottom = box
    across, down = (right - left) // 4, (bottom - top) // 4
    inner = (left + across, top + down, right - across, bottom - down)
    if inner[2] <= inner[0] or inner[3] <= inner[1]:
        inner = box

    return tuple(int(channel) for channel in ImageStat.Stat(image.crop(inner)).median)


def read_cells(image: Image.Image, columns: list[int], rows: list[int]) -> Image.Image:
    rgba = image.convert("RGBA")
    # Reading cells of one pixel one by one took 6 seconds for a finished scene of 640x512.
    if (len(columns) - 1, len(rows) - 1) == image.size:
        rgba.putalpha(rgba.getchannel("A").point(lambda alpha: 255 if alpha >= OPAQUE else 0))
        return rgba

    small = Image.new("RGBA", (len(columns) - 1, len(rows) - 1))
    for row in range(len(rows) - 1):
        for column in range(len(columns) - 1):
            box = (columns[column], rows[row], columns[column + 1], rows[row + 1])
            red, green, blue, alpha = middle_colour(rgba, box)
            small.putpixel((column, row), (red, green, blue, 255 if alpha >= OPAQUE else 0))

    return small
