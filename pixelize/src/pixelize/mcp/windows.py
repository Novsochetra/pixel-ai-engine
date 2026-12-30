from pixelize.mcp.editor import Editor, Problem, Shown


def list_windows(editor: Editor, _: dict) -> Shown:
    windows = editor.windows()
    lines = []
    for window in windows:
        pictures = ", ".join(f"{picture['id']}: {picture['name']}" for picture in window.get("pictures", []))
        current = " (last used)" if window["current"] else ""
        selected = " (selected)" if window["window"] == editor.target.page else ""
        lines.append(f"{window['window']}{current}{selected}: {pictures or 'no pictures reported'}")

    return "\n".join(lines) or "No Pixelize window is open.", []


def select_window(editor: Editor, given: dict) -> Shown:
    page = given["window"]
    if not any(window["window"] == page for window in editor.windows()):
        raise Problem("That Pixelize window is closed. List windows again.")

    if editor.target.page != page:
        editor.target.versions.clear()
    editor.target.page = page
    editor.target.verified = False

    return f"Selected Pixelize window {page} for this MCP session.", []


HANDLERS = {"list_windows": list_windows, "select_window": select_window}
