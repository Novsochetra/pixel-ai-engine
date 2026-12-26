import sys
from pathlib import Path

from PIL import Image

from pixelize import convert
from pixelize.convert import Options, Pixelized
from pixelize.report import reporter

SOURCE_SIDE = 512


def source_preview(image: Image.Image) -> Image.Image:
    preview = image.convert("RGBA")
    preview.thumbnail((SOURCE_SIDE, SOURCE_SIDE))

    return preview


# An agent's art shows on the Agents page while it is made: first the source, then the pixel art.
def pixelize(image: Image.Image, options: Options | None = None, name: str = "") -> Pixelized:
    options = options or Options()
    agent = reporter()
    if agent is None:
        return convert.pixelize(image, options)

    art = name or Path(sys.argv[0]).stem or "Picture"
    agent.report(art, "working", source_preview(image))
    try:
        result = convert.pixelize(image, options)
    except Exception as error:
        agent.report(art, "stuck", note=str(error))
        raise

    agent.report(art, "done", result.image)

    return result
