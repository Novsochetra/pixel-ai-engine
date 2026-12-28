# Scene checker

Looks at a scene of a pixel-art game and marks the weird spots: a hole in a wall, a root that
belongs to nothing, stone that looks like plastic. Each mark is a place and a few plain words. It
gives no scores. You have the last word: a spot you call fine is never marked again.

It knows no game. A game writes a **scan folder**, the checker writes `marks.json` into it, and
neither loads the other's code. It needs only Pillow: no model, no paid API.

## Run

```bash
cd scene-checker && uv sync
```

```bash
uv run scene-checker check <scan>                   # look by code, and write marks.json
uv run scene-checker check <scan> --zone 2          # one zone again; the marks of the others stay
uv run scene-checker eyes <scan> <new folder>       # close-ups and tasks for fresh agents
uv run scene-checker eyes <scan> <new folder> --zone 0 --zone 1    # of these zones only
uv run scene-checker answers <scan> <that folder>   # put what they saw into marks.json
uv run scene-checker page <scan> [<scan> ...]       # look at it all on http://127.0.0.1:8796
uv run scene-checker state <scan> <mark id> fine    # answer a mark: open, fixed or fine
uv run scene-checker circle <scan> [--zone <id>] --box X Y WIDTH HEIGHT --words "What is wrong"
uv run scene-checker remove <scan> <mark id>        # take your own circle away again
uv run scene-checker learn <scan> <mark id>         # put a mark into the book of bad examples
uv run scene-checker good <scan> X Y WIDTH HEIGHT   # put a good part of a scene into the book
```

Each says in plain lines what it found and what it could not check. A failure is one plain sentence
on stderr, and the exit code is not 0.

A game's own page calls `state`, `circle` and `remove` and never writes `marks.json` itself, so the
memory and the book stay right. `state` and `circle` print the changed mark as one line of JSON. A
circle in a ride needs `--zone`, because its places do not say which ride they are in.

## Connect a new game

Write a folder with `scan.json` and its pictures. This is the least it needs:

```json
{
  "version": 1, "game": "my-game", "scene": "cave",
  "zones": [{ "id": "0", "name": "The cave", "left": 0, "right": 384, "top": 0, "bottom": 216 }],
  "shots": [{ "file": "0.png", "zone": "0", "x": 0, "y": 0, "width": 384, "height": 216, "kind": "full" }]
}
```

- All places are game pixels: x to the right, y down. A picture is 1 to 1, never enlarged.
- `kind` is `full` (what the player sees), `plain` (no hero, light or weather) or `ground` (only the
  ground, the rest clear). Give all three when you can: a guess from `ground` is much better.
- A zone with its own corner (a ride in a lift) says `"ownSpace": true`, and its things carry `zone`.

What the game tells more of, the checker can check more of:

| Check | Finds | Needs |
|---|---|---|
| `pixel-size` | pixels of more than one size | a picture |
| `blur` | a blurred picture, a soft edge | a picture (soft edges: `ground`) |
| `plastic` | one long clean line of light | a picture (`ground` is better) |
| `repeat` | a pattern that comes back too soon | a picture |
| `loose` | single pixels like dirt | a picture |
| `colours` | too many colours in one place | `ground` pictures |
| `gap` | a hole through solid ground | `ground` pictures and `ground` |
| `slant-cut` | cut stone that ends at a slant | the same, and a `material` that says stone, slab, brick or tile |
| `floating` | a thing that stands on nothing | `things` with `stands`, and `ground` |
| `apart` | a root far from its tree | `things`; with `holds` it is sure, by name it guesses |
| `mess` | far more things than on other screens | `things` |
| `walk-line` | a path one cannot see | `walk` |
| `source` | a picture with no painting or no Pixelize run | `pictures` |

What it cannot check is in `notChecked`, with the reason. When one fault comes back many times in a
zone, you get three marks and a count: often it is one picture used again and again. For `plastic`
you get one.

## The eyes

Code cannot see that a thing is odd. `eyes` makes a folder for agents that did not make the art:
close-ups at 3x or more with rulers, a good picture of a like material under each, and a few bad examples
from the book. Give each `task-*.md` to its own fresh agent (a Claude Code subagent; Sonnet is good
enough), with only this:

> Read `<path of the task file>` and do exactly what it says. Open only the files it names.

There are two kinds of task. `places` asks what holds a thing up and where the edges meet. `stuff`
asks what a thing is made of. One agent that was asked both forgot the second. Then run `answers`:
it drops what makes no sense and says so, and makes one mark of two for the same spot.

One copied thing in many places (`repeat` or `plastic`, with like colours, in one zone) is one mark,
and its words say where the others are. Call it fine, and the others are fine too.

An agent reads about 59,000 tokens of its own before the first picture; 12 pictures add only about
30,000. So few agents with many pictures cost least: make one package for all the zones you want
(`--zone 0 --zone 1`), not one for each. Six zones of one mission need 13 agents, about 1.3 million
tokens; with 12 pictures each and a package for each zone it was 28 agents and 2.8 million. An agent type with only the tools to read and to write
should start with less; we have not measured it.

## The book

`~/.scene-checker/` (or `SCENE_CHECKER_HOME`) is yours, and all games share it:

- `book/bad`: a close-up, the place of the fault, your sentence, and the fixed picture once there is one.
  Each circle you draw on the page adds a page here.
- `book/good`: what good looks like.
- `memory`: what you called fine or fixed, for each scene. It outlives a new scan.

A spot you called fixed opens again if a later scan still shows it.

## The page

The scene is large, the marks lie on it, and the list is beside it. Press a mark to go there at 3x.

| Key | Does |
|---|---|
| ↑ ↓ | the mark before or after |
| F, O | Fixed, It is fine (then it goes to the next one) |
| C | circle a spot, and write what is wrong |
| + − 0 | larger, smaller, the whole zone |

Where two pictures of the scan meet, a far mountain or tower can look cut. The far layers move with
the camera, so two pictures never fit there. The game itself has no such cut.

## How good is it

Tested on 2026-12-28 on seven bad pictures of one game and six pictures of the same places after the
fix. The agents saw neither the answers nor the book's page of the picture under test.

| The fault | Found by |
|---|---|
| a, the whole place is a mess | eyes |
| b, terrace stones like plastic | code: all three parts the user circled, and none of them after the fix. The eyes missed it twice |
| c, a root far from its tree | eyes |
| d, two thin slots beside an arch | eyes: one of the two. With `ground` pictures, code can find such slots |
| e, slabs cut at a slant | eyes: two of the three in the picture |
| f, wall stones like plastic, a loose grey bar | eyes: the stones, once a second agent looked only at what things are made of. Code: the bar, as plastic |
| g, round pads like balls | eyes, but not cleanly: they marked the waterfall between the pads and the round stones beside it |

On the six good pictures:

- Code made 13 plastic marks. All 13 look wrong: sky, water, old carved stone. Each one says "not sure".
- Code made 8 marks for pixels of two sizes. All 8 are true: the hero and one temple are drawn finer.
- The eyes made 26 marks. By our own look about 16 are fair (a block that floats, a bank cut straight),
  and about 10 are wrong or taste.

On three real missions code makes 9, 5 and 15 marks, in about 2.5 seconds each. The first version
flooded them. We looked at its wrong marks and changed the rules for `gap`, `mess`, `walk-line`,
`apart`, `loose` and `plastic`, so these three missions are no blind test. Nearly all `plastic` marks
there are still wrong (stone edges, water). In one zone the eyes made 7 marks, about 5 of them fair.

The first blind test, on a fourth mission (91 pictures): code made 12 marks, and none was a fault a
player sees. Four of them were piers with their feet in water, and that is repaired. In one zone four
agents made 16 marks, about 12 of them fair; that is 11 marks now that one copied thing is one mark.

In that zone two agents, each alone with 25 pictures, both found the three holes that the small batches
had found. Neither found a loose rope and a dark block on a waterfall, which the small batches had
marked "not sure". For the most finds, use `--per-agent 12`.

What these numbers do not prove:

- Seven faults of one game are few. The second kind of task was made after the first missed f, so f
  is no blind test of it.
- `gap`, `floating`, `slant-cut`, `walk-line` and `holds` are tested on made-up scenes with planted
  faults. We saw no true fault of these kinds that they found in the real missions.
- Nobody but us judged what is fair. The user's answers on the page are the real test.

## Tests

```bash
uv run pytest && npm test
```

`npm test` runs the page's JavaScript tests on Node's own runner, with nothing to install.
