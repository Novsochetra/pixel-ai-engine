from scene_checker.book.store import Page

FAULTS = {
    "gap": "one can see through a wall or the ground where pieces should meet",
    "floating": "a thing stands on nothing or hangs from nothing",
    "apart": "a thing is far from what it belongs to, or belongs to nothing",
    "slant-cut": "cut stone, planks or bricks end at a slant or are cut off by a straight line",
    "plastic": "stone, wood or plants look like plastic: long and smooth, one clean shine, round and even",
    "repeat": "the same piece comes again and again",
    "pixel-size": "some pixels are larger or smaller than those beside them",
    "blur": "soft or smeared pixels",
    "mess": "too many things; near and far look the same; one cannot see at once where to walk",
    "odd": "anything else that looks wrong",
}

PLACES = """In a close-up, the upper part is the scene. The lower part, if there is one, is a good picture of a like
material: ask how the scene is different from it. In each close-up go through these, one after the other:

1. Follow each edge where two materials meet: wall and ceiling, wall and floor, stone and earth, land and water.
   Is there a hole, a slot, or a straight cut where there should be none? Look for small ones too.
2. Take each thing. What holds it up? What does it grow from or belong to?
3. Look at the ends of slabs, steps and beams. Are they cut the way a mason or a carpenter cuts them?
4. What is the strangest spot in this close-up? Is it wrong, or only unusual?

In a picture with `screen` in its name, ask only this: can one see the hero, the way to walk and what is dangerous
in one second? If not, mark the screen as `mess`."""

STUFF = """Another agent looks for holes and lost things. You look only at what things are made of. In a close-up, the
upper part is the scene. The lower part, if there is one, is a good picture of a like material.
In each close-up, name to yourself each material: stone, brick, wood, earth, leaves, cloth. Then ask of each one:

1. Would you believe that it is this material, if you saw only this part? Or is it plastic, rubber or a pipe?
   Real stone has joints, holes, cracks, dirt and broken corners. Real wood has grain, splits and stains.
   Real plants have single leaves. Plastic is long and smooth, has one clean light line along its edge,
   and its shapes are round, even and all alike, like balls, pillows or sweets.
   Some things are smooth in life too: bamboo, glazed pots, metal, ice, wet leaves. That is no fault.
2. Is one part drawn in another way than the parts beside it: larger or smaller pixels, smoother, cleaner, softer?
3. Does the same piece come again and again?

Mark the whole area that has the fault, not one stone of it."""

QUESTIONS = {"places": PLACES, "stuff": STUFF}
# What each kind of look must learn from the book first.
TEACHES = {
    "places": ("gap", "floating", "apart", "slant-cut", "mess", "odd"),
    "stuff": ("plastic", "repeat", "pixel-size", "blur", "colours"),
}

TASK = """# Find what looks wrong

You look at close-ups of a scene from a 2D pixel-art game. You did not make this art, and you do not know who did.
Agents miss faults because they look at the whole and trust it. So look at one close-up at a time, slowly.

Open only the files named here. Do not search for other files. Run no program, except one to see that your own
answer is whole JSON. Open up to six pictures in one step: it saves much time. Still judge each one alone.

## 1. Learn from these examples first

A person marked these faults in other scenes. Open each picture.

{examples}

## 2. Look at each picture, one at a time

{looks}

{questions}

These are not faults: the hero, enemies, people, their weapons, words and signs of the game, fire, smoke,
rain, and things cut off only by the border of the close-up or by a sign of the game.

## 3. Write your answer

Write the file `{answers}` in this folder:

```json
{{
  "looked": ["the name of each picture you opened"],
  "marks": [
    {{"picture": "0-close-01", "x": 120, "y": 88, "width": 24, "height": 16,
      "fault": "gap", "words": "One can see the sky through the wall here.", "sure": "high"}}
  ]
}}
```

- `x`, `y`, `width`, `height`: read them from the rulers round the scene. They are places in the game's world, not
  in the picture file. Put a tight box on the fault.
- `fault`: one of these. {faults}
- `words`: one short plain sentence. Say what is wrong and with what thing.
- `sure`: `high` when a person would see it at once when you point at it, else `low`.
- No scores, no praise. Many close-ups have no fault at all: then add no mark for them.
  A wrong mark costs the user's time.
"""


def example_line(number: str, page: Page) -> str:
    return f"- `examples/{number}.png`: {page.words} (`{page.fault}`)"


def brief(names: list[str], examples: list[tuple[str, Page]], look_for: str, answers: str) -> str:
    faults = "; ".join(f"`{name}`: {meaning}" for name, meaning in FAULTS.items())
    known = "\n".join(example_line(number, page) for number, page in examples) or "There are no examples yet."

    return TASK.format(examples=known, looks="\n".join(f"- `pictures/{name}.png`" for name in names),
                       answers=answers, faults=faults, questions=QUESTIONS[look_for])
