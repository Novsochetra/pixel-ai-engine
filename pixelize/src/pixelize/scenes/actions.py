from pixelize.app.agents import LONGEST_NAME, words
from pixelize.app.api import Refused
from pixelize.app.asker import Asker, drawer_of
from pixelize.scenes.board import Board
from pixelize.scenes.edits.canvas import facts_in


def new_scene(board: Board, given: dict, asker: Asker) -> dict:
    facts = facts_in(given)
    if "name" not in facts:
        raise Refused("Give the scene a name.")

    scene = board.add(facts, asker.name)

    return board.whole(scene.number, asker.name)


def edit(board: Board, given: dict, asker: Asker) -> dict:
    scene, work = board.edit(given.get("scene"), given.get("edits"), drawer_of(given, asker).name)

    return {**board.whole(scene.number, asker.name), "made": work.made}


# Everybody takes back their own steps. The user may take back an agent's too.
def whose(given: dict, asker: Asker) -> str:
    other = words(given.get("of"), LONGEST_NAME)
    if other and not asker.is_user:
        raise Refused("You can take back only your own steps.")

    return other or asker.name


def undo(board: Board, given: dict, asker: Asker) -> dict:
    scene, did_change = board.step_back(given.get("scene"), "undo", asker.name, whose(given, asker))

    return {**board.whole(scene.number, asker.name), "did_change": did_change}


def redo(board: Board, given: dict, asker: Asker) -> dict:
    scene, did_change = board.step_back(given.get("scene"), "redo", asker.name, whose(given, asker))

    return {**board.whole(scene.number, asker.name), "did_change": did_change}


def remove(board: Board, given: dict, asker: Asker) -> dict:
    scene = board.find(given.get("scene"))
    if not asker.is_user and scene.agent != asker.agent:
        raise Refused(f"{scene.facts['name']} is not yours to remove. Ask the user.")

    board.remove(scene)

    return {}


ACTIONS = {"new": new_scene, "edit": edit, "undo": undo, "redo": redo, "remove": remove}
