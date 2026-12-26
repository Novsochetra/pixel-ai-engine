from itertools import count
from threading import Condition

PAGE_WAIT = 25.0
ANSWER_WAIT = 60.0
# After a restart of Pixelize its window asks again within two seconds.
WINDOW_WAIT = 5.0


class NoWindow(RuntimeError):
    pass


# The open window holds the pictures and their undo steps, so Claude's commands wait here until that
# window takes them, and its answers go back the same way.
class Relay:
    def __init__(self) -> None:
        self.changed = Condition()
        self.page: str | None = None
        self.gone: set[str] = set()
        self.commands: list[dict] = []
        self.answers: dict[int, dict | None] = {}
        self.window_wait = WINDOW_WAIT
        self.numbers = count(1)

    # With two windows open, the one used last gets the commands.
    def claim(self, page: str) -> None:
        with self.changed:
            self.gone.discard(page)
            self.page = page
            self.changed.notify_all()

    def leave(self, page: str) -> None:
        with self.changed:
            self.gone.add(page)
            self.page = None if self.page == page else self.page
            self.changed.notify_all()

    def is_current(self, page: str) -> bool:
        return page not in self.gone and self.page in (None, page)

    def take(self, page: str, wait: float = PAGE_WAIT) -> dict | None:
        with self.changed:
            if self.page is None and page not in self.gone:
                self.page = page
                self.changed.notify_all()

            self.changed.wait_for(lambda: page in self.gone or (self.commands and self.is_current(page)), wait)
            if not self.commands or not self.is_current(page):
                return None

            self.page = page

            return self.commands.pop(0)

    def answer(self, number: int, answer: dict) -> None:
        with self.changed:
            # An answer nobody waits for any more is dropped, so it does not pile up.
            if number in self.answers:
                self.answers[number] = answer
                self.changed.notify_all()

    def send(self, command: dict, wait: float = ANSWER_WAIT) -> dict:
        with self.changed:
            if not self.changed.wait_for(lambda: self.page is not None, self.window_wait):
                raise NoWindow("No Pixelize window is open. Open this address in a browser.")

            number = next(self.numbers)
            sent = {**command, "number": number}
            self.commands.append(sent)
            self.answers[number] = None
            self.changed.notify_all()
            self.changed.wait_for(lambda: self.answers[number] is not None, wait)

            answer = self.answers.pop(number)
            if answer is None:
                self.commands = [waiting for waiting in self.commands if waiting is not sent]
                raise NoWindow("The Pixelize window did not answer. Bring it to the front or reload it.")

            return answer
