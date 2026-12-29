import base64
import io
import json
import zipfile

from PIL import Image

from pixelize.mcp.editor import Editor, Problem, Shown, image_of, title
from pixelize.mcp.files import write_files
from pixelize.mcp.letters import palette_text
from pixelize.mcp.preview import close_up, whole_box, zoom_for
from pixelize.mcp.scenes_seen import after_change, ask, scene_of, screen_of, seen
from pixelize.mcp.scenes_text import listed
from pixelize.mcp.tools import full_path

WITH_FILE = ("add", "swap", "paint")


def list_scenes(editor: Editor, _: dict) -> Shown:
    scenes = json.loads(editor.fetch("/api/scenes"))["scenes"]

    return "\n".join(map(listed, scenes)) or "There is no scene yet. Make one with new_scene.", []


def new_scene(editor: Editor, given: dict) -> Shown:
    scene = ask(editor, "new", given)

    return f"Made scene {scene['number']}, {scene['name']}, {scene['width']}x{scene['height']}.", []


def look_at_scene(editor: Editor, given: dict) -> Shown:
    scene = scene_of(editor, given["scene"])
    only = {"only": ",".join(map(str, given["only"]))} if "only" in given else {}
    if "scroll" in given:
        return seen(editor, scene, screen_of(scene, given["scroll"]), {"scroll": given["scroll"], **only})

    left, top, right, bottom = given.get("area", (0, 0, scene["width"] - 1, scene["height"] - 1))
    if left > right or top > bottom:
        raise Problem("The area is [left, top, right, bottom].")

    return seen(editor, scene, (left, top, right + 1, bottom + 1), {"frame": int(given.get("frame", True)), **only})


def with_file(edit: dict) -> dict:
    path = full_path(edit["path"])
    if not path.is_file():
        raise Problem(f"{path} not found.")

    body = path.read_bytes()
    if "cut" in edit:
        left, top, right, bottom = edit["cut"]
        part = io.BytesIO()
        Image.open(path).convert("RGBA").crop((left, top, right + 1, bottom + 1)).save(part, "PNG")
        body = part.getvalue()

    sent = {name: value for name, value in edit.items() if name not in ("path", "cut")}

    return {"name": path.stem, **sent, "source": str(path), "png": base64.b64encode(body).decode()}


def change_scene(editor: Editor, given: dict) -> Shown:
    if any(edit.get("do") == "review" for edit in given["edits"]):
        raise Problem("Only a review writes the reviewer's notes. Have one with review_scene.")

    edits = [with_file(edit) if edit.get("do") in WITH_FILE and "path" in edit else edit for edit in given["edits"]]
    scene = ask(editor, "edit", {"scene": given["scene"], "edits": edits})
    made = f" New: {', '.join(map(str, scene['made']))}." if scene["made"] else ""

    return after_change(editor, scene, f"Done.{made}")


def undo_scene(editor: Editor, given: dict) -> Shown:
    scene = ask(editor, "redo" if given.get("redo") else "undo", {"scene": given["scene"]})
    if not scene["did_change"]:
        return "Others changed the same things since, so nothing went back.", []

    return after_change(editor, scene, "Done.")


def open_scene_picture(editor: Editor, given: dict) -> Shown:
    scene = scene_of(editor, given["scene"])
    layer = next((layer for layer in scene["layers"] if layer["id"] == given["layer"]), None)
    if layer is None:
        raise Problem(f"Scene {scene['number']} has no layer {given['layer']}.")

    command = {"do": "scene", "scene": scene["number"], "part": layer["picture"], "agent": editor.agent}
    answer = editor.ask(command)
    image = image_of(answer["png"])
    copies = sum(other["picture"] == layer["picture"] for other in scene["layers"])
    where = "1 layer" if copies == 1 else f"{copies} layers"

    return (f"{title(answer)} Draw on it with draw; it shows on {where} of the scene at once. "
            f"{palette_text(image)}"), [close_up(image, whole_box(image), zoom_for(whole_box(image)))]


def export_scene(editor: Editor, given: dict) -> Shown:
    scene, folder = scene_of(editor, given["scene"]), full_path(given["folder"])
    with zipfile.ZipFile(io.BytesIO(editor.fetch(f"/api/scenes/zip?scene={scene['number']}"))) as files:
        bodies = {name: files.read(name) for name in files.namelist()}

    write_files(folder, bodies, bool(given.get("overwrite")))

    return f"Wrote {len(bodies)} files to {folder}: scene.json says where each picture lies.", []


def remove_scene(editor: Editor, given: dict) -> Shown:
    ask(editor, "remove", given)

    return f"Removed scene {given['scene']}.", []


HANDLERS = {"list_scenes": list_scenes, "new_scene": new_scene, "look_at_scene": look_at_scene,
            "change_scene": change_scene, "open_scene_picture": open_scene_picture, "undo_scene": undo_scene,
            "export_scene": export_scene, "remove_scene": remove_scene}
