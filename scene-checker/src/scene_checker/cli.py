import argparse
import sys
from pathlib import Path

from scene_checker.commands import (
    add_answers_of_user,
    run_answers,
    run_check,
    run_eyes,
    run_good,
    run_learn,
    run_page,
    scan_folder,
    scan_folders,
)
from scene_checker.deciding import Refused
from scene_checker.reading import BadScan


def add_eyes(commands) -> None:
    eyes = scan_folder(commands.add_parser("eyes", help="make close-ups and tasks for fresh agents"), run_eyes)
    eyes.add_argument("out", type=Path, help="a new folder for the package")
    eyes.add_argument("--zone", action="append", help="only this zone; give it again for one more")
    eyes.add_argument("--per-agent", type=int, default=24, help="the most pictures for one agent (24)")
    eyes.add_argument("--leave-out", action="append", default=[], metavar="GAME/SCENE",
                      help="show nothing of this place from the book; to test the checker")

    answers = scan_folder(commands.add_parser("answers", help="put the agents' answers into marks.json"), run_answers)
    answers.add_argument("package", type=Path, help="the package folder the agents answered in")


def add_book(commands) -> None:
    learner = scan_folder(commands.add_parser("learn", help="put a mark into the book of bad examples"), run_learn)
    learner.add_argument("mark", help="the id of the mark in marks.json")

    good = scan_folder(commands.add_parser("good", help="put a part of a scan into the book as a good one"), run_good)
    good.add_argument("box", type=int, nargs=4, metavar=("X", "Y", "WIDTH", "HEIGHT"))
    good.add_argument("--words", default="", help="what is good about it")
    good.add_argument("--zone")


def parser() -> argparse.ArgumentParser:
    top = argparse.ArgumentParser(prog="scene-checker", description="Find the weird spots in a pixel-art scene.")
    commands = top.add_subparsers(required=True)

    checker = scan_folders(commands.add_parser("check", help="look at a scan by code and write marks.json"), run_check)
    checker.add_argument("--zone", help="look at this zone only and keep the marks of the others")

    add_eyes(commands)
    add_book(commands)
    add_answers_of_user(commands)

    page = scan_folders(commands.add_parser("page", help="open scans in the browser"), run_page)
    page.add_argument("--port", type=int, default=8796)
    page.add_argument("--no-browser", action="store_true", help="do not open the browser")

    return top


def main() -> None:
    args = parser().parse_args()
    try:
        args.run(args)
    except (BadScan, Refused) as error:
        sys.exit(f"scene-checker: {error}")
