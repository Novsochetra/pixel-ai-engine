import json
import re
import sys
from pathlib import Path

import pytest
from PIL import Image

from pixel_training import cli, models
from pixel_training.work import Work, work_line

PROMPTS = Path(__file__).parents[1] / "prompts.json"
WORK = re.compile(r"^\[(\d+)/(\d+)\]", re.M)


def test_a_work_line_starts_with_its_number_and_the_total():
    assert work_line(2, 8, "next picture") == "[2/8] next picture"


def test_work_counts_every_call_of_each_counted_model(capsys):
    work = Work(3)
    front = work.counted(lambda prompt, image, seed: seed)
    turner = work.counted(lambda prompt, image, seed: seed * 10)

    assert [front("a", None, 1), turner("a", None, 2), turner("a", None, 3)] == [1, 20, 30]
    assert WORK.findall(capsys.readouterr().out) == [("1", "3"), ("2", "3"), ("3", "3")]


@pytest.fixture
def data(tmp_path, monkeypatch):
    blank = lambda prompt, image, seed: Image.new("RGB", (256, 256), (200, 30, 30))  # noqa: E731
    monkeypatch.setattr(models, "pick_device", lambda: "cpu")
    monkeypatch.setattr(models, "free_memory", lambda: None)
    monkeypatch.setattr(models, "generator_for", lambda *given: blank)
    for name, task in (("rotate-v2", "rotate"), ("create-v1", "create")):
        (tmp_path / "runs" / name / "final").mkdir(parents=True)
        (tmp_path / "runs" / name / "run.json").write_text(json.dumps({"settings": {"task": task, "size": 256}}))

    return tmp_path


def generate(monkeypatch, folder: Path, *words):
    argv = ["pixel-train", "--data", str(folder), "generate", "a knight", "--prompts", str(PROMPTS), *words]
    monkeypatch.setattr(sys, "argv", argv)
    cli.main()


# The dashboard shows how far a job has got from these lines; each one is a picture drawn.
def test_generate_counts_its_fronts_and_turns_as_one_job(data, monkeypatch, capsys):
    generate(monkeypatch, data, "--seeds", "2", "--lora", "rotate-v2", "--sprite", "64")

    assert WORK.findall(capsys.readouterr().out) == [(str(number), "8") for number in range(1, 9)]


def test_generate_without_turning_counts_its_fronts_only(data, monkeypatch, capsys):
    generate(monkeypatch, data, "--seeds", "3", "--facing", "side", "--sprite", "64")

    assert WORK.findall(capsys.readouterr().out) == [(str(number), "3") for number in range(1, 4)]
