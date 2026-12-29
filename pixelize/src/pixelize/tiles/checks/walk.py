from PIL import ImageStat

from pixelize.tiles.checks.scene import Scene
from pixelize.tiles.records import Mark

WORDS = "The walk line is not clearly brighter than the wall under it."
# How many times as light as the wall the line one walks on must be.
BRIGHTER = 1.2
# In pixels of a 16 pixel tile: the part of the line it looks at, and the rows a hero stands on.
PART, FIRST, LAST = 64, 1, 5


def walk(scene: Scene) -> list[Mark]:
    mat, tile, unit = scene.wear.dressed or scene.wear.mat, scene.tile, scene.unit
    wall = ImageStat.Stat(scene.wear.fill.convert("L")).mean[0]
    parts = [(x, tile + FIRST * unit, x + PART * unit, tile + LAST * unit) for x in range(0, mat.width, PART * unit)]
    lights = [(ImageStat.Stat(mat.crop(box).convert("L"), mat.crop(box).getchannel("A")).mean[0], box) for box in parts]
    darkest, box = min(lights)

    return [scene.mark_of("walk", WORDS, "mat", box)] if darkest < wall * BRIGHTER else []
