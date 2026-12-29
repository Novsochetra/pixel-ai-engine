import re
from dataclasses import asdict, replace

from pixelize.app.api import MOST_COLOURS, MOST_FREE, Refused, colours_named
from pixelize.own_palettes import OwnPalettes
from pixelize.palettes import FEWEST_COLOURS
from pixelize.tiles.painting import ORDER
from pixelize.tiles.settings import KINDS, TILES, Settings

CODE = re.compile(r"#[0-9a-fA-F]{6}")
SHARES = {"wall_grey": (0, 1), "wall_light": (0.2, 2), "middle_dark": (0, 1),
          "edge_grey": (0, 1), "edge_light": (0.2, 2)}
WHOLES = {"colours": (FEWEST_COLOURS, MOST_COLOURS), "wall_from": (0, 2048), "free": (0, MOST_FREE)}


def number(value: object, low: float, high: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, int | float) or not low <= value <= high:
        raise Refused(f"{name} must be a number from {low} to {high}.")

    return value


def read_colour(value: object, name: str) -> str | None:
    if value is not None and not (isinstance(value, str) and CODE.fullmatch(value)):
        raise Refused(f"{name} must be a colour like #3c2a22, or null to let Pixelize pick it.")

    return value


def read_ends(value: object) -> tuple[int, int] | None:
    if value is None:
        return None

    if not isinstance(value, list | tuple) or len(value) != 2:
        raise Refused("ends must be two places on the painted top, or null to let Pixelize find them.")

    return tuple(int(number(at, 0, 4096, "ends")) for at in value)


def read_turned(value: object) -> dict[str, str]:
    if not isinstance(value, dict) or any(name not in ORDER or other not in ORDER for name, other in value.items()):
        raise Refused(f'turned must be like {{"right": "left"}}, with {", ".join(ORDER)}.')

    return value


READERS = {"shade": lambda value: read_colour(value, "shade"), "back": lambda value: read_colour(value, "back"),
           "ends": read_ends, "turned": read_turned}


def read_one(name: str, value: object) -> object:
    if name in READERS:
        return READERS[name](value)

    if name in WHOLES:
        return int(number(value, *WHOLES[name], name))

    if name in SHARES:
        return number(value, *SHARES[name], name)

    choices = {"kind": tuple(KINDS), "tile": TILES}.get(name)
    if choices is None:
        raise Refused(f"There is no setting {name}. The settings: "
                      f"{', '.join(name for name in asdict(Settings()) if name != 'own')}.")

    if value not in choices:
        raise Refused(f"{name} must be one of: {', '.join(map(str, choices))}.")

    return value


# A set that was removed since stays in the tiles made from it.
def palette_in(settings: Settings, name: object, own: OwnPalettes) -> dict:
    if name == settings.palette and own.codes(name) is None:
        return {}

    return {"palette": name, "own": colours_named(own, str(name), settings.colours).own}


# Only what is given changes.
def changed_settings(settings: Settings, given: object, own: OwnPalettes) -> Settings:
    if not isinstance(given, dict):
        raise Refused("Send the settings as an object.")

    palette = palette_in(settings, given["palette"], own) if "palette" in given else {}
    rest = {name: read_one(name, value) for name, value in given.items() if name != "palette"}

    return replace(settings, **rest, **palette)
