from scene_checker.boxes import Box, alike, around, cell_boxes, clusters, joined, share_inside


def test_two_boxes_are_as_alike_as_the_area_they_share():
    assert alike(Box(0, 0, 10, 10), Box(0, 0, 10, 10)) == 1
    assert alike(Box(0, 0, 10, 10), Box(20, 0, 10, 10)) == 0
    assert alike(Box(0, 0, 10, 10), Box(5, 0, 10, 10)) == 50 / 150


def test_a_small_box_can_lie_inside_a_large_one():
    assert share_inside(Box(2, 2, 4, 4), Box(0, 0, 100, 100)) == 1


def test_points_that_touch_make_one_group():
    groups = clusters([(0, 0), (1, 1), (5, 5)])

    assert sorted(len(group) for group in groups) == [1, 2]


def test_cells_side_by_side_make_one_box():
    assert cell_boxes([(0, 0), (1, 0)], 16) == [Box(0, 0, 32, 16)]


def test_boxes_within_reach_are_joined_until_none_is_left():
    boxes = [Box(0, 0, 4, 4), Box(6, 0, 4, 4), Box(12, 0, 4, 4), Box(50, 0, 4, 4)]

    assert joined(boxes, 3) == [Box(0, 0, 16, 4), Box(50, 0, 4, 4)]


def test_a_box_around_boxes():
    assert around([Box(2, 3, 1, 1), Box(9, 9, 1, 1)]) == Box(2, 3, 8, 7)
