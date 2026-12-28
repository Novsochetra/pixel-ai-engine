from pathlib import Path

import pytest
from scenes import block, shot, stone, thing, write_scan

from scene_checker.checking import by_code, settled
from scene_checker.checks import PartlyChecked, apart
from scene_checker.marks import Mark
from scene_checker.memory import remember
from scene_checker.reading import read_scan
from scene_checker.scan import Scan

SCENE = {"id": "0", "name": "The cave", "left": 0, "right": 384, "top": 0, "bottom": 216}
RIDE = {"id": "ride-0", "name": "The lift", "left": 0, "right": 384, "top": 0, "bottom": 216, "ownSpace": True}


# The ride lies over the scene: both count from their own corner.
@pytest.fixture
def lift(tmp_path: Path):
    def make(**more) -> Scan:
        shots = [shot("scene.png", stone(), "full"), shot("ride.png", stone(seed=2), "full", zone="ride-0")]
        ride = {**RIDE, **more.pop("ride", {})}

        return read_scan(write_scan(tmp_path / "lift", shots, zones=[SCENE, ride], **more))

    return make


def spot(zone: str, **more) -> Mark:
    return Mark(40, 40, 20, 20, "blur", "Soft.", zone=zone, **more)


def test_each_space_holds_only_its_own(lift):
    scan = lift(ground=[block(0, 150, 384, 66), {**block(0, 0, 50, 216), "zone": "ride-0"}],
                ride={"walk": [[[0, 200], [384, 200]]]}, walk=[[[0, 150], [384, 150]]])
    scene, ride = scan.spaces()

    assert [box.y for box, _ in scene.ground] == [150]
    assert [box.width for box, _ in ride.ground] == [50]
    assert ride.walk == [[(0, 200), (384, 200)]]
    assert [one.path.name for one in ride.shots] == ["ride.png"]


def test_a_ride_the_game_tells_nothing_of_is_not_called_checked(lift):
    report = by_code(lift(things=[thing("jar", (10, 10, 20, 20))]).spaces())
    why = next(entry["why"] for entry in report.not_checked if entry["name"] == "mess")

    assert "mess" in report.checked
    assert why == "The lift: This needs the list of things."


def test_marks_at_one_place_in_two_spaces_stay_two(lift):
    marks = settled(lift(), [spot("0"), spot("ride-0")])

    assert [mark.zone for mark in marks] == ["0", "ride-0"]
    assert len({mark.id for mark in marks}) == 2


def test_a_fine_spot_in_the_lift_says_nothing_of_the_scene(lift):
    scan = lift()
    remember(scan, spot("ride-0", id="fine-one", state="fine"))

    assert [mark.state for mark in settled(scan, [spot("0"), spot("ride-0")])] == ["open", "fine"]


def test_a_place_with_no_zone_named_is_in_the_scene(lift):
    assert lift().zone_at(spot("").box) == "0"


def test_a_thing_far_from_what_the_game_says_it_holds_is_marked(lift):
    scan = lift(ground=[block(0, 150, 384, 66)], things=[
        thing("tree", (100, 50, 40, 100)),
        thing("near root", (138, 100, 20, 50), None, holds="tree"),
        thing("far root", (300, 40, 20, 50), None, holds="tree"),
        thing("sign", (200, 100, 20, 50), None, holds="ground"),
        thing("lost sign", (200, 20, 20, 50), None, holds="ground"),
    ])
    with pytest.raises(PartlyChecked) as partly:
        apart.find(scan.spaces()[0])

    marks = partly.value.found

    assert [(mark.thing, mark.sure) for mark in marks] == [("far-root", "high"), ("lost-sign", "high")]


def test_finer_drawing_is_told_though_its_place_is_not_known(tmp_path):
    shots = [shot("one.png", stone(), "full", finer=0), shot("two.png", stone(seed=3), "full", x=384, finer=900)]
    report = by_code(read_scan(write_scan(tmp_path / "fine", shots)).spaces())
    why = next(entry["why"] for entry in report.not_checked if entry["name"] == "pixel-size")

    assert "drawn finer" in why
    assert "pixel-size" in report.checked


def test_a_missing_finer_is_not_zero(tmp_path):
    def why(name: str, **more) -> str | None:
        report = by_code(read_scan(write_scan(tmp_path / name, [shot("one.png", stone(), "full", **more)])).spaces())

        return next((entry["why"] for entry in report.not_checked if entry["name"] == "pixel-size"), None)

    assert "does not say" in why("untold", finer=None)
    assert why("told", finer=0) is None
