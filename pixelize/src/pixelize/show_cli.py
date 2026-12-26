import argparse
from http.client import HTTPException
from pathlib import Path

from pixelize.cli import opened
from pixelize.report import STATES, Kept, Reporter, address, agent_name


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(prog="pixelize-show", description="Show an agent's art on Pixelize's Agents page.")
    root.add_argument("picture", type=Path, nargs="?", help="the art as it is now")
    root.add_argument("--art", help="what the art is (default: the picture's name)")
    root.add_argument("--agent", help="who makes it (default: PIXELIZE_AGENT, or the project's folder)")
    root.add_argument("--state", choices=STATES, default="working")
    root.add_argument("--note", default="", help="a few words, such as what it waits for")

    return root


def main() -> None:
    root = parser()
    args = root.parse_args()
    if not args.picture and not args.art:
        root.error("give a picture, or --art")

    art = args.art or args.picture.stem
    agent = Reporter(args.agent or agent_name(), address())
    try:
        agent.send(art, args.state, opened(args.picture) if args.picture else None, args.note)
    except Kept as kept:
        return print(kept)
    except (OSError, HTTPException) as error:
        raise SystemExit(f"Not shown: no Pixelize with an Agents page answers at {agent.address} ({error}).") from None

    print(f"Shown: {agent.agent}, {art}, {args.state}.")
