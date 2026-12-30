import base64
from http.client import HTTPException
from pathlib import Path

from PIL import Image

from pixelize.app.api import SIZE_LIMIT
from pixelize.mcp.editor import Editor, Problem, Shown, image_of, title
from pixelize.mcp.frames import frames
from pixelize.mcp.letters import palette_text
from pixelize.mcp.look import look
from pixelize.mcp.preview import changed_pixels, close_up, previews, whole_box, zoom_for
from pixelize.report import STATES, Kept, Reporter

LARGEST_SCALE = 16
AS_IT_IS = "same"


def listed(picture: dict, agent: str) -> str:
    showing = " The user sees this one now." if picture["showing"] else ""
    own = " You opened this one." if agent and picture.get("openedBy") == agent else ""

    return title(picture) + showing + own


def list_pictures(editor: Editor, _: dict) -> Shown:
    lines = [listed(picture, editor.agent) for picture in editor.ask({"do": "list"})["pictures"]]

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

    settings = {name: str(given[name]) for name in ("palette", "free", "colours", "width") if name in given}
    if given.get("as_it_is"):
        settings = {"width": AS_IT_IS}

    if "clear_background" in given:
        settings["background"] = "clear" if given["clear_background"] else "keep"

    url = "data:application/octet-stream;base64," + base64.b64encode(path.read_bytes()).decode()
    answer = editor.ask({"do": "open", "name": path.name, "url": url, "settings": settings, "agent": editor.agent})
    image = image_of(answer["png"])

    return f"{title(answer)} {palette_text(image)}", [close_up(image, whole_box(image), zoom_for(whole_box(image)))]


def new_picture(editor: Editor, given: dict) -> Shown:
    asked = {name: given[name] for name in ("name", "width", "height")}
    answer = editor.ask({"do": "blank", **asked, "agent": editor.agent})

    return f"{title(answer)} It is empty: draw on it.", []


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
    command = {"do": "draw", "picture": given["picture"], "steps": given["steps"], "agent": editor.agent,
               "expectedVersion": editor.version(given["picture"], given.get("expected_version"))}

    return changed(editor.ask(command))


def undo(editor: Editor, given: dict) -> Shown:
    return changed(editor.ask({"do": "undo", "picture": given["picture"], "agent": editor.agent,
                               "expectedVersion": editor.version(given["picture"], given.get("expected_version"))}))


def redo(editor: Editor, given: dict) -> Shown:
    return changed(editor.ask({"do": "redo", "picture": given["picture"], "agent": editor.agent,
                               "expectedVersion": editor.version(given["picture"], given.get("expected_version"))}))


# The file is written by then, so the save worked even when the window does not know the command.
def tell_saved(editor: Editor, answer: dict) -> None:
    editor.tell({"do": "saved", "agent": editor.agent, "picture": answer["picture"], "version": answer.get("version")})


def close_picture(editor: Editor, given: dict) -> Shown:
    answer = editor.ask({"do": "close", "picture": given["picture"], "agent": editor.agent})

    return f"Closed {answer['name']}.", []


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
    tell_saved(editor, answer)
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


HANDLERS = {"list_pictures": list_pictures, "open_picture": open_picture, "new_picture": new_picture, "look": look,
            "frames": frames, "draw": draw, "undo": undo, "redo": redo, "save": save,
            "close_picture": close_picture, "report": report}
