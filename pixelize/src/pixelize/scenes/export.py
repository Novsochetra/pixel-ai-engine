import io
import json
import zipfile

from pixelize.scenes.board import Board
from pixelize.scenes.draw import Wanted, drawn
from pixelize.scenes.order import layers_in_order
from pixelize.scenes.pictures import as_png
from pixelize.scenes.records import GROUPS, LAYERS, MARKS, PICTURES, Scene

VERSION = 1
# A whole mission in one picture would not fit in memory, nor open anywhere.
MOST_PIXELS = 40_000_000


def file_name(name: str) -> str:
    return "-".join("".join(letter if letter.isalnum() else " " for letter in name.lower()).split()) or "picture"


def picture_files(scene: Scene) -> dict[int, str]:
    seen: dict[str, int] = {}
    files = {}
    for number, row in scene.tables[PICTURES].items():
        name = file_name(row["name"])
        seen[name] = seen.get(name, 0) + 1
        files[number] = f"pictures/{name}{f'-{number}' if seen[name] > 1 else ''}.png"

    return files


def layer_facts(scene: Scene, number: int, files: dict[int, str]) -> dict:
    row = scene.tables[LAYERS][number]
    group = scene.tables[GROUPS].get(row["group"])

    return {"name": row["name"], "file": files[row["picture"]], "x": row["x"], "y": row["y"],
            "mirrored": row["is_mirrored"], "speed": row["speed"], "start": row["start"],
            "repeated": row["is_repeated"], "group": group["name"] if group else None}


def is_for_game(scene: Scene, number: int) -> bool:
    row = scene.tables[LAYERS][number]
    group = scene.tables[GROUPS].get(row["group"], {})

    return not (row["is_guide"] or row["is_hidden"] or group.get("is_hidden"))


# What a game needs to lay the scene out itself: each layer from the back to the front, and the pictures. Hidden
# layers and guides stay here.
def scene_facts(scene: Scene, files: dict[int, str]) -> dict:
    facts = scene.facts
    layers = [layer_facts(scene, number, files) for number in layers_in_order(scene.tables)
              if is_for_game(scene, number)]
    marks = sorted(({"name": row["name"], "x": row["x"]} for row in scene.tables[MARKS].values()),
                   key=lambda mark: mark["x"])

    return {"version": VERSION, "name": facts["name"], "folder": facts["folder"], "width": facts["width"],
            "height": facts["height"], "marks": marks, "layers": layers}


def exported(board: Board, scene: Scene) -> dict[str, bytes]:
    files = picture_files(scene)
    facts = scene_facts(scene, files)
    used = {layer["file"] for layer in facts["layers"]}
    found = {"scene.json": json.dumps(facts, indent=2).encode()}
    found |= {file: board.shelf.png(scene.number, scene.tables[PICTURES][number]["look"]) or b""
              for number, file in files.items() if file in used}
    if facts["width"] * facts["height"] <= MOST_PIXELS:
        wanted = Wanted((0, 0, facts["width"], facts["height"]), has_guides=False)
        found["scene.png"] = as_png(drawn(scene, wanted, board.shelf.look))

    return found


def zipped(board: Board, scene: Scene) -> bytes:
    body = io.BytesIO()
    with zipfile.ZipFile(body, "w") as folder:
        for name, file in exported(board, scene).items():
            folder.writestr(name, file)

    return body.getvalue()
