from scene_checker.checks import (
    apart,
    blur,
    colours,
    crowded,
    floating,
    gaps,
    loose,
    pixel_size,
    repeats,
    shine,
    slant,
    sources,
    walk_line,
)
from scene_checker.checks.reason import CannotCheck, PartlyChecked

CHECKS = {
    "gap": gaps.find,
    "floating": floating.find,
    "apart": apart.find,
    "slant-cut": slant.find,
    "walk-line": walk_line.find,
    "mess": crowded.find,
    "pixel-size": pixel_size.find,
    "blur": blur.find,
    "colours": colours.find,
    "repeat": repeats.find,
    "plastic": shine.find,
    "loose": loose.find,
    "source": sources.find,
}

__all__ = ["CHECKS", "CannotCheck", "PartlyChecked"]
