import argparse
import json
from dataclasses import asdict
from pathlib import Path

from scene_checker.boxes import Box
from scene_checker.checking import check
from scene_checker.deciding import add_good, circle, decide, learn, remove_circle
from scene_checker.eyes.answers import add_answers
from scene_checker.eyes.package import Wanted, write_package
from scene_checker.marks import STATES, Mark, Report


def told(report: Report) -> str:
    open_marks = [mark for mark in report.marks if mark.state == "open"]
    lines = [f"{len(open_marks)} spots to look at."]
    lines += [f"  {mark.zone} {mark.x},{mark.y}  {mark.fault} ({mark.foundBy}, {mark.sure}): {mark.words}"
              for mark in open_marks]
    lines += [f"Not checked, {entry['name']}: {entry['why']}" for entry in report.not_checked]

    return "\n".join(lines)


def run_check(args: argparse.Namespace) -> None:
    for folder in args.scans:
        print(f"{folder}: {told(check(folder, args.zone))}", flush=True)


def run_eyes(args: argparse.Namespace) -> None:
    tasks = write_package(args.scan, args.out, Wanted(args.zone or [], args.leave_out, args.per_agent))
    print("Give each file to a fresh agent that did not make the art:")
    print("\n".join(str(task) for task in tasks))


def run_answers(args: argparse.Namespace) -> None:
    report, refused = add_answers(args.scan, args.package)
    print("\n".join([told(report), *(f"Left out, {why}" for why in refused)]))


def run_learn(args: argparse.Namespace) -> None:
    print(f"In the book now: {learn(args.scan, args.mark).words}")


def run_good(args: argparse.Namespace) -> None:
    page = add_good(args.scan, Box(*args.box), args.words, args.zone or "")
    print(f"In the book now, as a good picture: {page.id}")


# A game's own page reads the changed mark as one line.
def tell_mark(mark: Mark) -> None:
    print(json.dumps(asdict(mark), ensure_ascii=False))


def run_state(args: argparse.Namespace) -> None:
    tell_mark(decide(args.scan, args.mark, args.state))


def run_circle(args: argparse.Namespace) -> None:
    tell_mark(circle(args.scan, Box(*map(round, args.box)), args.words, args.zone or ""))


def run_remove(args: argparse.Namespace) -> None:
    remove_circle(args.scan, args.mark)


def run_page(args: argparse.Namespace) -> None:
    from scene_checker.page.server import open_page

    open_page(args.scans, args.port, not args.no_browser)


def add_answers_of_user(commands) -> None:
    state = scan_folder(commands.add_parser("state", help="say that a mark is fixed or fine"), run_state)
    state.add_argument("mark", help="the id of the mark in marks.json")
    state.add_argument("state", choices=STATES)

    drawn = scan_folder(commands.add_parser("circle", help="mark a spot yourself"), run_circle)
    drawn.add_argument("--zone", help="the zone of the spot; a ride needs it")
    drawn.add_argument("--box", type=float, nargs=4, required=True, metavar=("X", "Y", "WIDTH", "HEIGHT"))
    drawn.add_argument("--words", required=True, help="what is wrong there")

    remove = scan_folder(commands.add_parser("remove", help="take your own circle away again"), run_remove)
    remove.add_argument("mark", help="the id of your circle in marks.json")


def scan_folder(command: argparse.ArgumentParser, run) -> argparse.ArgumentParser:
    command.set_defaults(run=run)
    command.add_argument("scan", type=Path, help="the scan folder a game wrote")

    return command


def scan_folders(command: argparse.ArgumentParser, run) -> argparse.ArgumentParser:
    command.set_defaults(run=run)
    command.add_argument("scans", type=Path, nargs="+", help="the scan folders a game wrote")

    return command
