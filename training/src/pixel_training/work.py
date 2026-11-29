from dataclasses import dataclass

from pixel_training.models import Generate


# The dashboard reads a line that starts "[n/total]" as the job being on its n-th piece of work. A
# sampling progress bar can't say it: on a Mac it fills long before the GPU is done.
def work_line(number: int, total: int, what: str) -> str:
    return f"[{number}/{total}] {what}"


@dataclass
class Work:
    total: int
    number: int = 0

    def next(self, what: str) -> None:
        self.number += 1
        print(work_line(self.number, self.total, what), flush=True)

    # Every picture the model draws is one piece of work.
    def counted(self, generate: Generate) -> Generate:
        def draw(prompt, image, seed):
            self.next("next picture")

            return generate(prompt, image, seed)

        return draw
