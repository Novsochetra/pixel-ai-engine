import base64
import io
import json
import zipfile
from urllib.parse import urlencode

from PIL import Image

from pixelize.mcp.editor import Editor, Problem, Shown, image_of, title
from pixelize.mcp.letters import palette_text
from pixelize.mcp.preview import close_up, whole_box, zoom_for
from pixelize.mcp.tiles_text import listed, told
from pixelize.mcp.tools import full_path

# The room is far wider than a preview: beyond this it is shown in parts, one under the other.
PART = 384
FEW = 4


def ask(editor: Editor, action: str, body: dict) -> dict:
    return json.loads(editor.fetch(f"/api/tiles/{action}", {**body, "agent": editor.agent}))


def all_sets(editor: Editor) -> list[dict]:
    return json.loads(editor.fetch("/api/tiles"))["sets"]


def set_of(editor: Editor, number: int) -> dict:
    found = next((tiles for tiles in all_sets(editor) if tiles["number"] == number), None)
    if found is None:
        raise Problem("There is no such tile set. List them with list_tile_sets.")

    return found


def picture_of(editor: Editor, tiles: dict, name: str) -> Image.Image:
    query = urlencode({"set": tiles["number"], "name": name})

    return Image.open(io.BytesIO(editor.fetch(f"/api/tiles/picture?{query}"))).convert("RGBA")


def parts_of(image: Image.Image) -> list[Image.Image]:
    if image.width <= 2 * PART:
        return [close_up(image, whole_box(image), zoom_for(whole_box(image)))]

    lefts = range(0, image.width, PART)[:FEW + 1]

    return [close_up(image, (left, 0, min(left + PART, image.width), image.height), 2) for left in lefts]


def list_tile_sets(editor: Editor, _: dict) -> Shown:
    return "\n".join(map(listed, all_sets(editor))) or "There is no tile set yet. Make one with make_tiles.", []


def painting_words(editor: Editor, given: dict) -> Shown:
    query = urlencode({name: given[name] for name in ("material", "cover") if name in given})
    words = json.loads(editor.fetch(f"/api/tiles/words?{query}"))

    return f"For the ground block:\n\n{words['pattern']}\n\nFor decor:\n\n{words['decor']}", []


def read_painting(text: str) -> dict:
    path = full_path(text)
    if not path.is_file():
        raise Problem(f"{path} not found.")

    return {"source": str(path), "png": base64.b64encode(path.read_bytes()).decode()}


def make_tiles(editor: Editor, given: dict) -> Shown:
    paintings = {name: read_painting(path) for name, path in given.get("paintings", {}).items()}
    body = {"paintings": paintings, "settings": given.get("settings", {})}
    if "set" in given:
        tiles = ask(editor, "change", {**body, "set": given["set"]})
    else:
        tiles = ask(editor, "new", {**body, "name": given.get("name", "")})

    return told(tiles), parts_of(picture_of(editor, tiles, "room"))


def look_at_tiles(editor: Editor, given: dict) -> Shown:
    tiles, step = set_of(editor, given["set"]), given.get("step", "room")
    if step == "tiles":
        return told(tiles), [picture for name in tiles["made"] for picture in parts_of(picture_of(editor, tiles, name))]

    image = picture_of(editor, tiles, step)
    if "area" not in given:
        return told(tiles), parts_of(image)

    left, top, right, bottom = given["area"]
    box = max(left, 0), max(top, 0), min(right + 1, image.width), min(bottom + 1, image.height)
    if box[0] >= box[2] or box[1] >= box[3]:
        raise Problem(f"That area is outside the picture of {image.width}x{image.height}.")

    return told(tiles), [close_up(image, box, zoom_for(box))]


# The picture opens in the editor, where draw, look and undo work on it as on any other.
def open_tiles(editor: Editor, given: dict) -> Shown:
    tiles = set_of(editor, given["set"])
    if tiles["agent"] not in ("", editor.agent):
        raise Problem(f"{tiles['name']} belongs to {tiles['agent']}. Change a set of your own, or one of the user's.")

    command = {"do": "tiles", "set": given["set"], "tile": given.get("picture", "room"), "agent": editor.agent}
    answer = editor.ask(command)
    colours = palette_text(picture_of(editor, tiles, "pixels"))

    return (f"{title(answer)} Draw on it with draw: each pixel changes in every tile that shows it and in the room. "
            f"Keep to the set's own colours. {colours}"), parts_of(image_of(answer["png"]))


def change_tile_room(editor: Editor, given: dict) -> Shown:
    tiles = ask(editor, "room", given)

    return told(tiles), parts_of(picture_of(editor, tiles, "room"))


def place_decor(editor: Editor, given: dict) -> Shown:
    tiles = ask(editor, "decor", given)

    return told(tiles), parts_of(picture_of(editor, tiles, "room"))


def answer_tile_note(editor: Editor, given: dict) -> Shown:
    return told(ask(editor, "answer", given)), []


def export_tiles(editor: Editor, given: dict) -> Shown:
    tiles, folder = set_of(editor, given["set"]), full_path(given["folder"])
    with zipfile.ZipFile(io.BytesIO(editor.fetch(f"/api/tiles/zip?set={tiles['number']}"))) as files:
        bodies = {folder / name: files.read(name) for name in files.namelist()}

    there = [path.name for path in bodies if path.exists()]
    if there and not given.get("overwrite"):
        raise Problem(f"{folder} already has {', '.join(there)}. Choose another folder, or set overwrite if the user "
                      "agreed.")

    folder.mkdir(parents=True, exist_ok=True)
    for path, body in bodies.items():
        path.write_bytes(body)

    warning = "" if tiles["yes_at"] else " The user has not said yes to these tiles yet."

    return f"Wrote {', '.join(path.name for path in bodies)} to {folder}.{warning}", []


HANDLERS = {"list_tile_sets": list_tile_sets, "tile_painting_words": painting_words, "make_tiles": make_tiles,
            "look_at_tiles": look_at_tiles, "open_tiles": open_tiles, "change_tile_room": change_tile_room,
            "place_decor": place_decor, "answer_tile_note": answer_tile_note, "export_tiles": export_tiles}
