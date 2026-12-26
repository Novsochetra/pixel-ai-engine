from pathlib import Path
from types import ModuleType

STATIC = Path(__file__).parent / "static"
REVIEWER_PAGE = "/reviewer/"


def static_file(path: str, folder: Path = STATIC) -> Path | None:
    relative = "index.html" if path in ("", "/") else path.lstrip("/")
    target = (folder / relative).resolve()

    return target if target.is_relative_to(folder.resolve()) and target.is_file() else None


def page_file(path: str, reviewer: ModuleType | None) -> Path | None:
    if reviewer and path.startswith(REVIEWER_PAGE):
        return static_file(path.removeprefix(REVIEWER_PAGE), reviewer.STATIC)

    return static_file(path)
