import json

import pytest

live = pytest.importorskip("pixelize.reviewer.live")
from_json = pytest.importorskip("jiter").from_json


# Every way the text can be cut, down to one letter at a time.
@pytest.mark.parametrize("piece", [1, 5, 1000])
def test_strokes_are_never_half_read_or_told_twice(piece):
    steps = [{"do": "pixels", "colour": "#101010", "points": [[10, 11], [12, 13], [14, 15]]},
             {"do": "stamp", "at": [10, 20], "rows": ["aa", "bb"], "key": {"a": "#ffffff", "b": "#000000"}},
             {"do": "pixels", "points": [[16, 17]], "colour": "#202020"},
             {"do": "fill", "at": [1, 1], "colour": "clear"}]
    written = json.dumps({"place": 12, "say": "I draw", "steps": steps})
    told = []
    listener = live.Live(told.append)
    for end in range(piece, len(written) + piece, piece):
        listener.read(from_json(written[:end].encode(), partial_mode=True))

    strokes = [step for part in told for step in part.get("steps", [])]
    points = [point for step in strokes for point in step.get("points", [])]
    assert told[0] == {"place": 12, "say": "I draw", "draws": False}
    assert points == [[10, 11], [12, 13], [14, 15], [16, 17]]
    assert [step for step in strokes if step["do"] == "stamp"] == [steps[1]]
