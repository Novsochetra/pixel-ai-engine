from PIL import Image
from scenes import SIZE, block, ground_picture, larger, shot, stone

from scene_checker.boxes import Box, share_inside
from scene_checker.checking import by_code
from scene_checker.checks import gaps, loose, repeats, shine
from scene_checker.marks import merged

CALM = (90, 80, 70, 255)


# A game that shows each drawn pixel as 2x2: single pixels and thin lines are twice as large there.
def test_checks_count_drawn_pixels_when_a_game_shows_them_larger(scan_of):
    drawn = stone((SIZE[0] // 2, SIZE[1] // 2))
    drawn.paste(CALM, (0, 0, 192, 40))
    for at in range(10):
        drawn.putpixel((20 + at * 4, 10 + at % 3 * 5), (240, 240, 240, 255))

    marks = loose.find(scan_of(shot("plain.png", larger(drawn, 2))))

    assert len(marks) == 1
    assert share_inside(Box(40, 20, 72, 20), marks[0].box) == 1


# Two shots of a moving camera show the same ground; one hole is one mark.
def test_two_shots_over_one_place_give_one_mark(scan_of):
    left, right = ground_picture(), ground_picture()
    left.paste((0, 0, 0, 0), (300, 170, 304, 190))
    right.paste((0, 0, 0, 0), (100, 170, 104, 190))
    scan = scan_of(shot("a.png", left, "ground"), shot("b.png", right, "ground", x=200),
                   ground=[block(0, 150, 600, 66)])

    assert len(merged(gaps.find(scan))) == 1


# A ride in a lift is a zone of its own that lies over the next one.
def test_a_mark_keeps_the_zone_of_its_picture(scan_of):
    zones = [{"id": name, "name": name, "left": 0, "right": 384, "top": 0, "bottom": 216} for name in ("0", "ride-0")]
    shiny = Image.new("RGBA", SIZE, CALM)
    shiny.paste((220, 210, 190), (60, 100, 160, 101))
    scan = scan_of(shot("a.png", stone()), shot("b.png", shiny, "full", zone="ride-0"), zones=zones)

    assert [mark.zone for mark in shine.find(scan)] == ["ride-0"]


def test_a_picture_of_one_colour_breaks_no_check(scan_of):
    empty = Image.new("RGBA", SIZE)
    scan = scan_of(shot("plain.png", Image.new("RGBA", SIZE, CALM)), shot("ground.png", empty, "ground"))

    assert by_code([scan]).marks == []


def test_a_very_small_picture_breaks_no_check(scan_of):
    assert by_code([scan_of(shot("plain.png", stone((20, 12))))]).marks == []


# The end of a repeat was given a few lines too many, as some misses are let through.
def test_a_repeat_ends_where_the_last_piece_ends(scan_of):
    picture = stone()
    for at in range(4):
        picture.paste(stone((40, 24), seed=9), (20 + at * 40, 24))

    assert [mark.box for mark in repeats.find(scan_of(shot("plain.png", picture)))] == [Box(20, 24, 160, 24)]
