from importlib import import_module
from types import ModuleType

FOLDER = "pixelize.reviewer"


# The reviewer is a guest: when its folder is gone, Pixelize works the same without it.
def reviewer_part(name: str) -> ModuleType | None:
    try:
        return import_module(f"{FOLDER}.{name}")
    except ModuleNotFoundError as error:
        if (error.name or "").startswith(FOLDER):
            return None

        raise
