import base64
from http.client import HTTPException
from pathlib import Path

from PIL import Image

from pixelize.app.api import SIZE_LIMIT
from pixelize.mcp.editor import Editor, Problem, Shown, image_of, title
from pixelize.mcp.frames import frames
from pixelize.mcp.letters import letters_text, palette_text
from pixelize.mcp.preview import changed_pixels, close_up, previews, whole_box, zoom_for
from pixelize.report import STATES, Kept, Reporter

LARGEST_SCALE = 16
# What the window calls a picture opened with no pixel changed.
AS_IT_IS = "same"


def list_pictures(editor: Editor, _: dict) -> Shown:
    pictures = editor.ask({"do": "list"})["pictures"]
    lines = [title(picture) + (" The user sees this one now." if picture["showing"] else "") for picture in pictures]

    return "\n".join(lines) or "No picture is open. Open one with open_picture.", []


def full_path(text: str) -> Path:
    path = Path(text).expanduser()
    if not path.is_absolute():
        raise Problem("Give the whole path, from / on.")

    return path


def open_picture(editor: Editor, given: dict) -> Shown:
    path = full_path(given["path"])
    if not path.is_file():
        raise Problem(f"{path} not found.")

    if path.stat().st_size > SIZE_LIMIT:
        raise Problem(f"Too big: open at most {SIZE_LIMIT // 1_000_000} MB.")

    settings = {name: str(given[name]) for name in ("palette", "colours", "width") if name in given}
    if given.get("as_it_is"):
        settings = {"width": AS_IT_IS}

    if "clear_background" in given:
        settings["background"] = "clear" if given["clear_background"] else "keep"

    url = "data:application/octet-stream;base64," + base64.b64encode(path.read_bytes()).decode()
    answer = editor.ask({"do": "open", "name": path.name, "url": url, "settings": settings})
    image = image_of(answer["png"])

    return f"{title(answer)} {palette_text(image)}", [close_up(image, whole_box(image), zoom_for(whole_box(image)))]


def area_in(image: Image.Image, area: list[int] | None) -> tuple[int, int, int, int]:
    if area is None:
        return whole_box(image)

    left, top, right, bottom = area
    box = (max(0, left), max(0, top), min(image.width, right + 1), min(image.height, bottom + 1))
    if box[0] >= box[2] or box[1] >= box[3]:
        raise Problem(f"That area is outside the picture of {image.width}x{image.height}.")

    return box


def look(editor: Editor, given: dict) -> Shown:
    answer = editor.ask({"do": "read", "picture": given["picture"]})
    image = image_of(answer["png"])
    box = area_in(image, given.get("area"))
    part = image.crop(box)
    text = f"{title(answer)} {palette_text(part)}"
    if given.get("letters"):
        text += "\n" + letters_text(part, box[0], box[1])

    return text, [close_up(image, box, zoom_for(box))]


def changed(answer: dict) -> Shown:
    before, after = image_of(answer["before"]), image_of(answer["png"])
    if before.size != after.size:
        return f"{title(answer)} It was {before.width}x{before.height}.", previews(before, after)

    count, box = changed_pixels(before, after)
    if box is None:
        return f"{title(answer)} Nothing changed: the steps drew what was there, or drew outside.", []

    where = f"{count} pixels changed, from {box[0]},{box[1]} to {box[2] - 1},{box[3] - 1}."

    return f"{title(answer)} {where} Look at the result: fix or undo what is not right.", previews(before, after)


def draw(editor: Editor, given: dict) -> Shown:
    return changed(editor.ask({"do": "draw", "picture": given["picture"], "steps": given["steps"]}))


def undo(editor: Editor, given: dict) -> Shown:
    return changed(editor.ask({"do": "undo", "picture": given["picture"]}))


def redo(editor: Editor, given: dict) -> Shown:
    return changed(editor.ask({"do": "redo", "picture": given["picture"]}))


def save(editor: Editor, given: dict) -> Shown:
    path, scale = full_path(given["path"]), given.get("scale", 1)
    if scale not in range(1, LARGEST_SCALE + 1):
        raise Problem(f"Scale is a whole number from 1 to {LARGEST_SCALE}.")

    if path.suffix.lower() != ".png":
        raise Problem("Save as a .png: other kinds blur the pixels.")

    if path.exists() and not given.get("overwrite"):
        raise Problem(f"{path} is already there. Pick another name, or set overwrite if the user agreed to replace it.")

    if not path.parent.is_dir():
        raise Problem(f"There is no folder {path.parent}.")

    answer = editor.ask({"do": "read", "picture": given["picture"]})
    image = image_of(answer["png"])
    image.resize((image.width * scale, image.height * scale), Image.NEAREST).save(path)
    editor.report(answer["name"], "done")

    return f"Saved {path}, {image.width * scale}x{image.height * scale}.", []


def report(editor: Editor, given: dict) -> Shown:
    if given["state"] not in STATES:
        raise Problem(f"The state is one of: {', '.join(STATES)}.")

    image = Image.open(full_path(given["path"])).convert("RGBA") if "path" in given else None
    try:
        Reporter(editor.agent, editor.address).send(given["art"], given["state"], image, given.get("note", ""))
    except Kept as kept:
        return str(kept), []
    except (OSError, HTTPException):
        raise Problem(f"No Pixelize with an Agents page answers at {editor.address}.") from None

    return f"The Agents page shows {given['art']} as {given['state']}.", []


HANDLERS = {"list_pictures": list_pictures, "open_picture": open_picture, "look": look, "frames": frames, "draw": draw,
            "undo": undo, "redo": redo, "save": save, "report": report}
