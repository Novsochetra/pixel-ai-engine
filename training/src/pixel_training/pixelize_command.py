import argparse

from pixelize.cli import DESCRIPTION, add_options, run


# The pixelizer is its own package now; `pixel-train pixelize` stays so the command people know works.
def add_pixelize_parser(commands: argparse._SubParsersAction) -> None:
    add_options(commands.add_parser("pixelize", help=DESCRIPTION, description=DESCRIPTION))


def pixelize_command(args: argparse.Namespace) -> None:
    run(args)
