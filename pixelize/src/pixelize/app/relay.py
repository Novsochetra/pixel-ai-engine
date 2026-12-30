from itertools import count
from threading import Condition
from time import monotonic

PAGE_WAIT = 25.0
ANSWER_WAIT = 60.0
WINDOW_WAIT = 5.0
WINDOW_AGE = 90.0


class NoWindow(RuntimeError):
    pass


class Relay:
    def __init__(self) -> None:
        self.changed = Condition()
        self.page: str | None = None
        self.gone: set[str] = set()
        self.windows: dict[str, tuple[float, dict]] = {}
        self.commands: list[dict] = []
        self.answers: dict[int, dict | None] = {}
        self.delivered: dict[int, str] = {}
        self.window_wait = WINDOW_WAIT
        self.numbers = count(1)

    def see(self, page: str, info: dict | None = None) -> None:
        with self.changed:
            if page in self.gone:
                return

            previous = self.windows.get(page, (0, {}))[1]
            self.windows[page] = (monotonic(), info or previous)
            self.changed.notify_all()

    def open_windows(self) -> list[dict]:
        with self.changed:
            return [{"window": page, "current": page == self.page, **info}
                    for page, (seen, info) in self.windows.items() if monotonic() - seen < WINDOW_AGE]

    def claim(self, page: str) -> None:
        with self.changed:
            self.gone.discard(page)
            self.page = page
            self.see(page)

    def leave(self, page: str) -> None:
        with self.changed:
            self.gone.add(page)
            self.windows.pop(page, None)
            self.page = None if self.page == page else self.page
            self.changed.notify_all()

    def is_current(self, page: str) -> bool:
        return page not in self.gone and self.page in (None, page)

    def next_for(self, page: str) -> int | None:
        if page in self.gone:
            return None

        return next((i for i, command in enumerate(self.commands)
                     if command.get("_page", self.page or page) == page
                     and ("_page" in command or self.is_current(page))), None)

    def take(self, page: str, wait: float = PAGE_WAIT) -> dict | None:
        with self.changed:
            if page not in self.gone:
                self.see(page)
            if self.page is None and page not in self.gone:
                self.page = page
                self.changed.notify_all()

            self.changed.wait_for(lambda: page in self.gone or self.next_for(page) is not None, wait)
            index = self.next_for(page)
            if index is None:
                return None

            command = self.commands.pop(index)
            if "number" in command:
                self.delivered[command["number"]] = page

            return command

    def answer(self, number: int, answer: dict) -> None:
        with self.changed:
            if number in self.answers:
                self.answers[number] = answer
                self.changed.notify_all()

    def send(self, command: dict, wait: float = ANSWER_WAIT) -> dict:
        with self.changed:
            target = command.get("_page")
            available = lambda: target in self.windows if target else self.page is not None
            if not self.changed.wait_for(available, self.window_wait):
                raise NoWindow("The selected Pixelize window is closed. Select a window again." if target else
                               "No Pixelize window is open. Open this address in a browser.")

            number = next(self.numbers)
            sent = {**command, "number": number}
            self.commands.append(sent)
            self.answers[number] = None
            self.changed.notify_all()
            self.changed.wait_for(lambda: self.answers[number] is not None
                                  or (target is not None and target not in self.windows), wait)

            answer = self.answers.pop(number)
            page = self.delivered.pop(number, None)
            if answer is None:
                self.commands = [waiting for waiting in self.commands if waiting is not sent]
                if target and target not in self.windows:
                    raise NoWindow("The selected window closed. Check the picture before retrying in another window.")

                raise NoWindow("The Pixelize window did not answer. Check the picture before retrying.")

            return {**answer, "_page": page} if command.get("_identify") else answer
