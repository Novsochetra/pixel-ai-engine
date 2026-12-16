from PIL import Image, ImageChops, ImageMath

# Image models draw pixels of 4 or more; a bump at 2 is rounding in a very smooth picture.
SHORTEST_PIXEL = 3
LONGEST_PIXEL = 48
# Pixel art jumps colour again one pixel further along a row, wherever its grid has drifted to; a
# photo's jumps fall anywhere. Pixel art rose 0.04 (a ChatGPT scene) to 0.22 at its pixel size,
# photos 0.005 to 0.015.
CLEAR_RISE = 0.03
# A smoothly enlarged sprite repeats most clearly at two or three of its pixels, so a fraction
# of the size found that still rises this share as clearly is the true size.
FRACTION_SHARE = 0.3
FRACTIONS = (4, 3, 2)
# A fraction counts only this close to the peak it would divide: a bump at 5 is not half of 7.
FRACTION_GAP = 0.15
WHOLE_GAP = 0.15
WHOLES = (2, 3, 4, 5, 6)


def edge_strength(image: Image.Image, rows: bool = False) -> Image.Image:
    rgb = image.convert("RGB")
    if rows:
        rgb = rgb.transpose(Image.Transpose.TRANSPOSE)

    width, height = rgb.size
    steps = ImageChops.difference(rgb.crop((1, 0, width, height)), rgb.crop((0, 0, width - 1, height)))

    return ImageMath.lambda_eval(lambda args: args["step"] * args["step"], step=steps.convert("L").convert("F"))


def mean(image: Image.Image) -> float:
    return image.resize((1, 1), Image.Resampling.BOX).getpixel((0, 0))


def repeat_curve(strength: Image.Image) -> list[float]:
    width, height = strength.size

    def together(lag: int) -> float:
        ahead = strength.crop((lag, 0, width, height))
        behind = strength.crop((0, 0, width - lag, height))

        return mean(ImageMath.lambda_eval(lambda args: args["a"] * args["b"], a=ahead, b=behind))

    base = together(0) or 1.0

    return [together(lag) / base for lag in range(min(LONGEST_PIXEL, width // 4) + 1)]


def rise(curve: list[float], lag: int) -> float:
    if not curve[lag - 1] <= curve[lag] >= curve[lag + 1]:
        return 0.0

    # A pixel's repeat dips again before the next pixel; a bump on a slow slope (rounding in a very
    # smooth picture) does not, so the peak must stand above both sides.
    after = curve[lag + 1:2 * lag] or [curve[lag + 1]]

    return curve[lag] - max(min(curve[1:lag]), min(after))


def peak_centre(curve: list[float], lag: int) -> float:
    before, at, after = curve[lag - 1], curve[lag], curve[lag + 1]
    bend = before - 2 * at + after

    return lag + (0.5 * (before - after) / bend if bend else 0.0)


def smallest_fraction(curve: list[float], lag: int) -> int:
    clear = rise(curve, lag)
    for fraction in FRACTIONS:
        target = lag / fraction
        near = [step for step in range(round(target * (1 - FRACTION_GAP)), round(target * (1 + FRACTION_GAP)) + 1)
                if SHORTEST_PIXEL <= step < len(curve) - 1]
        best = max(near, key=lambda step: rise(curve, step), default=None)
        if best is not None and rise(curve, best) >= FRACTION_SHARE * clear:
            return best

    return lag


def size_from_curve(curve: list[float]) -> float | None:
    first = next((lag for lag in range(SHORTEST_PIXEL, len(curve) - 1) if rise(curve, lag) > CLEAR_RISE), None)

    return None if first is None else peak_centre(curve, smallest_fraction(curve, first))


def axis_pixel(strength: Image.Image) -> float | None:
    return size_from_curve(repeat_curve(strength))


def pixel_size(image: Image.Image) -> tuple[float, float] | None:
    across = axis_pixel(edge_strength(image))
    down = axis_pixel(edge_strength(image, rows=True))
    if across is None and down is None:
        return None

    # Pixels are square: an axis that shows no clear repeat takes the other's size, and one that
    # found a few pixels at once (a sprite with few edges one way) takes the other's too.
    across, down = across or down, down or across
    smaller, larger = sorted((across, down))
    if any(abs(larger / smaller - whole) <= WHOLE_GAP * whole for whole in WHOLES):
        return smaller, smaller

    return across, down
