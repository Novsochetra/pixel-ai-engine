from math import ceil

from pixelize.reviewer.prompt import MOST_PLACES


def between(value: int, least: int, most: int) -> int:
    return max(least, min(most, value))


def side(start: int, end: int, zoom: int, length: int) -> tuple[int, int]:
    first, last = sorted((start, end))
    low = between(first // zoom, 0, length - 1)

    return low, between(ceil(last / zoom) - 1, low, length - 1)


# Claude names places in the enlarged picture; the editor and the agents count the art's own pixels,
# both ends included.
def in_art(place: dict, zoom: int, size: tuple[int, int]) -> dict:
    box = place["box"]
    left, right = side(box["left"], box["right"], zoom, size[0])
    top, bottom = side(box["top"], box["bottom"], zoom, size[1])

    return {"area": [left, top, right, bottom], "wrong": place["wrong"], "fix": place["fix"]}


def places_in(answer: dict, zoom: int, size: tuple[int, int]) -> list[dict]:
    return [in_art(place, zoom, size) for place in answer["places"][:MOST_PLACES]]
