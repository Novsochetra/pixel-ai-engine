from scene_checker.marks import Mark


class CannotCheck(Exception):
    pass


# Some of it was checked, and the reason says which part was not.
class PartlyChecked(CannotCheck):
    def __init__(self, why: str, found: list[Mark]):
        super().__init__(why)
        self.found = found
