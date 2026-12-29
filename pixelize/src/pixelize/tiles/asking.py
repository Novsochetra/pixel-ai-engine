# What to ask ChatGPT or Krea for, so that the edges of the tiles are painted to meet. 64 painted pixels are one
# block of the game, and a rim no deeper than that fits in one tile.
PATTERN = """\
ONE PICTURE, 1536 x 1024: three separate pieces of a ground tile set for a 2D side view game, on flat magenta \
#FF00FF, with wide clear gaps of at least 60 pixels and no shadow on the magenta.

MATERIAL: {material}

STYLE: true pixel art, 16-bit arcade quality like the best Metal Slug backgrounds, hard square pixels all of one \
size, exactly 4 picture pixels each, 6 to 8 shades, no blur, no gradient, no glow, no loose single pixels. FLAT SIDE \
VIEW, straight from the side. Rough and old, never plastic: chips, cracks, small holes; every stone a different size \
and shape; no round pillows, no clean shine line, no even row of bricks, no straight ruler edge.

1. THE BLOCK, left side, 768 wide and 768 tall. One square block of ground. A rim of bright stones runs round ALL FOUR \
sides and round the four corners without a break, as one piece. The rim is only 50 to 64 pixels deep. On its inner \
side the stones get smaller, darker and fewer, and break up into the middle. The middle is one flat, very dark shade \
of the same material, with nothing in it. The outer edge is a little rough. The stones on the upper side are the \
brightest. NO grass on this block.

2. THE WINDOW, right side below, 448 wide and 448 tall. The same very dark middle as a square, with a square window of \
192 x 192 cut through its centre: the magenta shows in the window. The same rim of stones, 50 to 64 pixels deep, runs \
round the window, on all four sides and round its four inner corners without a break. The outer sides of this square \
have no rim: they are just the flat dark shade.

3. THE COVER, right side above, 640 wide and 110 tall. {cover} Its left and its right end are finished: they thin out. \
It is one long piece that will lie on top of the block.
"""
COVER = "A long strip of short fresh grass, seen from the side: a level bright band, blades of different length that \
hang down over the stones below, and a few taller tufts that stand up."

DECOR = """\
ONE PICTURE, 1536 x 1024: eight separate small pieces to put on top of ground tiles, on flat magenta #FF00FF, with \
wide clear gaps of at least 60 pixels and no shadow on the magenta. Same style and colours as the ground picture: true \
pixel art, hard square pixels, exactly 4 picture pixels each. FLAT SIDE VIEW.
Four that stand on the ground, with a flat foot: a big grass tuft, a small grass tuft, a fern, a group of loose stones.
Two that hang from an edge, flat above: hanging vines, hanging roots.
Two that lie on a wall: a patch of moss, a crack with small leaves.
"""


ANY_MATERIAL = "[say here what it is made of, and add a picture of the look you want]"


def painting_words(material: str = "", cover: str = "") -> dict[str, str]:
    made_of = material.strip().rstrip(".") or ANY_MATERIAL

    return {"pattern": PATTERN.format(material=f"{made_of}.", cover=cover.strip() or COVER), "decor": DECOR}
