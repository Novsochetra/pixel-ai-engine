# Pixelize

Turns any picture into real pixel art: one colour per pixel, a colour limit, nothing blurred. AI
pixel art (Krea, FLUX, ChatGPT) goes back onto the pixels its model meant; any other picture is cut
to a width you choose. It needs only Pillow: no model, no GPU, no download.

## Run

```bash
cd pixelize
uv sync
```

```bash
uv run pixelize temple.png                         # its own pixels, at most 64 colours
uv run pixelize temple.png --colours 24 --scale 4  # fewer colours, and a 4x copy to look at
uv run pixelize temple.png --palette pico-8        # only PICO-8's colours
uv run pixelize photo.jpg --width 96 --colours 16  # a photo, 96 pixels across
uv run pixelize hero.png --clear-background        # a sprite, its background made transparent
uv run pixelize *.png --out pixelized              # many at once, into one folder
```

It writes `<name>-pixel.png` next to each picture (or into `--out`), and `<name>-pixel-x4.png` with
`--scale 4`, and says what it did: `temple.png: 225x230 pixels, 64 colours, onto its own pixels of
about 4.5`.

A picture comes in one of two kinds, and the command tells them apart itself:

- **AI pixel art** (Krea, FLUX, ChatGPT, any "pixel art" prompt). The model meant a pixel grid but
  drew it with pixels of different sizes (Krea's are 3 to 7 picture pixels, about 4.5), soft edges, and no
  straight line through the whole picture. `repeat.py` finds how often the colour steps along each
  row and column (pixel art steps again one pixel further on; a photo steps anywhere), and
  `cuts.py` lays a cut on each real step, letting every pixel be a little wider or narrower than the
  next. Each pixel takes the colour of its middle. The result is the picture the model meant, at
  its own size: no `--width` needed.
- **Any other picture** (a photo, a painting). It has no pixels of its own, so it is cut into
  `--width` even pixels (128 if not given), keeping its shape.

Then the colours: at most `--colours` (2 to 256, 64 by default), found by merging the two that look
most alike again and again, so a small colour unlike anything near it (an eye, a lantern) stays.
`--palette` uses a classic palette's colours instead. A transparent picture stays transparent, and
`--clear-background` makes the background that touches the border transparent.

An area of one flat colour gives no sign of how many pixels it holds, so the result can have a row
or column more or less there than the model drew. It changes nothing you can see.

A picture drawn mostly in blocks of 2x2 of its own pixels (ChatGPT's slime) comes out at the size
of those blocks, losing its few single-pixel details. Give it `--width` (twice the width it chose)
to keep them.

## In Python

```python
from PIL import Image

from pixelize import Colours, Options, pixelize

result = pixelize(Image.open("temple.png"), Options(colours=Colours("pico-8", 16)))
result.image.save("temple-pixel.png")
print(result.image.size, result.pixel)  # (225, 230) 4.5: the size of the picture's own pixels, or None
```

The training part uses the same package for the sprite snap of Create and Rotate, and the
dashboard's Pixelize screen runs it through the server: add a picture, pick colours, Pixelize.

## Tests

```bash
uv run pytest
```

`tests/unit/` for the plain functions, `tests/integration/` for whole pictures and the command,
`tests/regression/` for the pictures that once came out wrong (Krea's drifting pixels, ChatGPT's
village and tileset).
