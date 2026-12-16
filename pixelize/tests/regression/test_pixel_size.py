from pixelize.repeat import size_from_curve


def curve_with(peaks: dict[int, float]) -> list[float]:
    curve = [1.0, 0.5] + [0.3] * 47
    for lag, height in peaks.items():
        curve[lag] = 0.3 + height

    return curve


def test_a_faint_repeat_still_counts_as_pixels():
    # Regression: ChatGPT's snowy village repeats only 0.04 at its pixel size, under the old bar of
    # 0.05, so it was taken for a photo and blurred to 128 pixels across.
    assert round(size_from_curve(curve_with({7: 0.04}))) == 7


def test_a_bump_that_is_not_half_the_size_is_not_taken_for_half():
    # Regression: in ChatGPT's tileset a bump at 5 was taken for half of a peak at 7, so the rows
    # got a size of 5 and the columns 8, and the tiles came out squeezed.
    assert round(size_from_curve(curve_with({5: 0.025, 7: 0.067}))) == 7
    assert round(size_from_curve(curve_with({4: 0.025, 8: 0.067}))) == 4


def test_a_bump_at_two_is_rounding_not_pixels():
    assert size_from_curve(curve_with({2: 0.2})) is None
