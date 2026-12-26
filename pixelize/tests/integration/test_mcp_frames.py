from window import RED, call, text_of


def test_the_frames_of_a_row_come_with_where_each_is_drawn(editor, window):
    window.picture.paste((0, 0, 0, 0), (0, 0, 32, 32))
    window.picture.paste(RED, (4, 20, 8, 30))
    window.picture.paste(RED, (20, 18, 24, 28))

    result = call(editor, "frames", picture=1)

    assert "Frame 1, area [0, 16, 15, 31]: left 4, right 7, top 4, bottom 13" in text_of(result)
    assert "Frame 2, area [16, 16, 31, 31]: left 4, right 7, top 2, bottom 11" in text_of(result)
    assert [part["type"] for part in result["content"]] == ["text", "image"]


def test_frames_asked_for_wrongly_are_explained(editor, window):
    assert "rows with frames are 2" in text_of(call(editor, "frames", picture=1, row=1))
    assert "columns and rows together" in text_of(call(editor, "frames", picture=1, columns=4))
