# Pixelize

Turns any picture into real pixel art: one colour per pixel, a colour limit, nothing blurred. AI
pixel art (Krea, FLUX, ChatGPT) goes back onto the pixels its model meant; any other picture is cut
to a width you choose. It needs only Pillow: no model, no GPU, no download.

## Run

```bash
cd pixelize
uv sync
```

```bash
uv run pixelize temple.png                         # its own pixels, at most 64 colours
uv run pixelize temple.png --colours 24 --scale 4  # fewer colours, and a 4x copy to look at
uv run pixelize temple.png --palette pico-8        # only PICO-8's colours
uv run pixelize temple.png --palette "Zone 1"      # only the colours of a set you made in the editor
uv run pixelize fern.png --palette zone.hex --free 6  # a file's colours, and up to 6 more it has nothing like
uv run pixelize photo.jpg --width 96 --colours 16  # a photo, 96 pixels across
uv run pixelize hero.png --clear-background        # a sprite, its background made transparent
uv run pixelize *.png --out pixelized              # many at once, into one folder
```

It writes `<name>-pixel.png` next to each picture (or into `--out`), and `<name>-pixel-x4.png` with
`--scale 4`, and says what it did: `temple.png: 225x230 pixels, 64 colours, onto its own pixels of
about 4.5`.

A picture comes in one of two kinds, and the command tells them apart itself:

- **AI pixel art** (Krea, FLUX, ChatGPT, any "pixel art" prompt). The model meant a pixel grid but
  drew it with pixels of different sizes (Krea's are 3 to 7 picture pixels, about 4.5), soft edges, and no
  straight line through the whole picture. `repeat.py` finds how often the colour steps along each
  row and column (pixel art steps again one pixel further on; a photo steps anywhere), and
  `cuts.py` lays a cut on each real step, letting every pixel be a little wider or narrower than the
  next. Each pixel takes the colour of its middle. The result is the picture the model meant, at
  its own size: no `--width` needed.
- **Any other picture** (a photo, a painting). It has no pixels of its own, so it is cut into
  `--width` even pixels (128 if not given), keeping its shape.

Then the colours: at most `--colours` (2 to 256, 64 by default), found by merging the two that look
most alike again and again, so a small colour unlike anything near it (an eye, a lantern) stays.
`--palette` uses a classic palette's colours instead, a colour set you made (see Colour sets), or a
`.hex` or `.gpl` file. A transparent picture stays transparent, and
`--clear-background` makes the background that touches the border transparent.

Finished pixel art, already one colour per pixel, keeps its size and pixels: it has a palette's few
colours and many sharp details one pixel wide, which enlarged art does not.

An area of one flat colour gives no sign of how many pixels it holds, so the result can have a row
or column more or less there than the model drew. It changes nothing you can see.

A picture drawn mostly in blocks of 2x2 of its own pixels (ChatGPT's slime) comes out at the size
of those blocks, losing its few single-pixel details. Give it `--width` (twice the width it chose)
to keep them.

## The editor

```bash
uv run pixelize-app
```

It opens Pixelize in your browser at http://127.0.0.1:8791 (`--port` for another, `--no-browser`
to only start it). Only this computer can reach it, and the pictures never leave it. It needs no
internet: its font, Inter, is kept with it (Open Font License, `app/static/fonts/LICENSE-Inter.txt`).

Drop pictures on it, or File > Open. Each one opens in a tab and is pixelized with the settings in
the Pixelize panel; change them and press Pixelize (⌘↩) to do it again, or All pictures.

| Part | What it does |
|---|---|
| Menu bar | File, Edit, View and Image hold every command with its keys; the sun or moon switches between the dark and light theme |
| Options bar | the tool, the view (Pixel art, Original, Split to compare both), the pixel grid, zoom, and export scale |
| Tools | Pencil (B), Eraser (E), Fill (G), Pick a colour (I), Select (M, see below), Move the view (H or hold Space), Undo (⌘Z), Redo (⇧⌘Z), the drawing colour |
| Navigator | the whole picture small, with the part on the canvas framed; click to go there |
| Frames (F) | plays a sheet of frames, see below |
| Repeat as a tile (T) | shows the picture 3 by 3, see below |
| Pixelize | palette or colour set, max colours, width, background |
| Palette | the picture's colours, most used first: click one to draw with it, replace it everywhere, or move every other open picture onto these colours |
| Status bar | size, colours, the picture's own pixel size, and the pixel and colour under the pointer |

On a phone, or any window under 768 px wide, the tools move to a bar at the bottom, and the
Pixelize and Palette panels slide up in a sheet: press Panels in the menu bar, and close it with
Done, Esc, a tap above it or a drag down. One finger draws; two fingers pinch to zoom
smoothly, resting on a whole zoom when they lift, and drag to move the view. A touch screen of any size gets controls of 44 px.

The wheel, a trackpad swipe or a pinch zooms smoothly around the pointer and comes to rest on a
whole-number zoom, so the art stays sharp; a mouse notch is one step. The grid shows from 6×. File >
Export PNG (⌘E) saves the picture at the export scale; Export all as ZIP (⇧⌘E) saves every open
picture in one zip.

The editor is plain JavaScript modules and a canvas served by Python's own web server, so it
needs nothing to install and nothing to build.

### Select

Select (M) and drag a box round a part. Then:

| To | Do this |
|---|---|
| Move it | drag it, or press an arrow: one pixel, eight with ⇧ |
| Copy it | hold ⌥ and drag, or ⌘C and ⌘V. It pastes at the same place in another frame or picture |
| Flip it | ⇧H left to right, ⇧V top to bottom |
| Delete it | ⌫, or ⌘X to cut it |
| Choose all, or nothing | ⌘A; ⌘D, Esc or a click beside it |

The same buttons show in the options bar, so a phone has them too. A part that moves never rubs out
what it passes over, and it stays in its own frame. Each move is one step of undo, and so is an arrow
held down.

### Repeat as a tile

The tile button (T) shows the picture 3 by 3, itself in the middle, so you see the seams of a ground,
a wall or a background. Draw anywhere: a stroke on a copy, or over a seam, draws on the picture itself.
Select works on the middle one. The pixel grid is off here, as its lines would hide the seams. With frames open, the frame that shows is repeated.

### Frames

The film button (F) cuts a sheet into its frames and plays them: characters, fire, water, anything
drawn in columns and rows of one size. It finds the columns and rows by itself; type them when it is
wrong. The bar under the canvas has, from the left:

| Button | What it does |
|---|---|
| Previous, Play, Next | ← , P and →. A press on the canvas stops the frames too |
| Show the frame before | O: the last frame shows faintly behind this one, so a jump is seen |
| Add a frame | N: puts a copy of this frame right after it, to draw the next pose on. One picture becomes a sheet this way |
| Row, speed | the movement to play, and how many frames a second |
| Columns × rows | how the sheet is cut; the button beside them finds the frames again |

You draw on the frame that shows, and never on the one next to it. ⇧ and an arrow moves the
drawing one pixel inside its frame, to mend a jump. The sheet stays one picture: undo and export work
as before.

Finished art keeps its size when Pixelize sees it is finished. To be sure, use File > Open as it is,
or Width > As it is: then no pixel and no colour changes.

File > New picture makes an empty one of up to 1024 pixels a side, to draw on from the first pixel.

### What is kept

All of it stays on this computer, saved by itself (only a picture you have reviewed goes out, see
"The reviewer"):

| What | Where | For how long |
|---|---|---|
| The open pictures, their frames and which one shows | this browser's storage, half a second after each change | until you or the agent that opened it closes the picture; 30 days for a window nobody opens again |
| The Agents page | `~/.pixelize/<port>/` (`PIXELIZE_HOME` for another folder) | 7 days |
| The tile sets | `~/.pixelize/<port>/tiles/` | until you remove them |
| The scenes | `~/.pixelize/<port>/scenes/` | until you remove them |

A reload brings a window's pictures back. So does a new window after the old one was closed. Undo
steps are not kept. A picture here is not a file: Export makes one.

## Codex and Claude in the editor

`pixelize-mcp` gives Codex, Claude and other MCP clients the same live editor tools. Start
`uv run pixelize-app` and keep the browser window open. Use the local `pixelize` MCP server for this editor. Project configuration is included in
`.codex/config.toml` and `.mcp.json`. Codex loads the project configuration for trusted projects.
Claude Code also has a configuration at the monorepo root. Restart the MCP session after changing its
configuration. For another client, launch `uv run pixelize-mcp --agent "Agent name"` from this
directory. Use distinct, consistent agent names so their work and undo history stay separate.

Each MCP session pins the first window it uses. Use `list_windows` and `select_window` to choose
another window. Use `focus_picture` to show a picture while working. A reload creates a new window ID, so select it again after reloading. Set
`PIXELIZE_WINDOW` to start pinned to a particular ID. The browser reports its pictures on its next
connection to the server. Reload an older editor tab after saving any work you need to keep.

`look` and `list_pictures` report the picture version. Drawing, undo and frame tools reject
stale versions. Read the picture again after a conflict. `undo_agent` undoes the agent's most recent
drawing pass where the pixels still match that pass. Conflicting pixels stay as they are. This history
is kept in the open window and is discarded on reload. The ordinary `undo` tool can undo anyone's
last edit.

For animation, `edit_frame` accepts coordinates relative to a selected cell of an evenly divided
sheet. `duplicate_frame` adds a column and duplicates the selected cell in its row.
`set_frame_duration` sets a duration in milliseconds, or null to use the player speed.
The timeline supports scrubbing, playback and onion skinning. PNG exports contain pixels only.
Frame durations are retained in browser storage, so keep a separate record when exporting a game
animation.

For layered sprites, use `new_sprite` and `add_sprite_layer`. Sprites use the Scenes workspace for
layer composition. Open each layer with `open_scene_picture` and draw on its linked picture.
Use `change_scene` to reorder, hide or lock layers, and `look_at_scene` with `frame: false` to
preview the composite. Each new sprite layer has its own editable picture.

| Tool | What it does |
|---|---|
| `list_pictures`, `open_picture` | the open pictures; open one more, pixelized, or as it is (`as_it_is`) |
| `new_picture` | an empty picture that Claude draws itself, from the first pixel |
| `frames` | one row of a sheet, its frames side by side on one ground line, with where each is drawn |
| `look` | a picture or a part of it, enlarged, with rulers and its colours; `letters` reads each pixel, `tiled` repeats it 3 by 3 |
| `draw` | pixels, lines, rectangles, fills, colour changes, stamps, moves, copies and flips, as one undo step |
| `undo`, `redo` | one step back or forward |
| `save` | a PNG; it never replaces a file unless told to |
| `close_picture` | closes a tab the agent opened itself, once its last change is saved; yours and other agents' stay open |
| `review` | marks what to fix; it works once the reviewer is on (see "The reviewer") |
| `report` | shows art made outside the editor on the Agents page, or that the agent waits or is stuck |
| `tile_painting_words`, `make_tiles` | the words to ask a painter with; a tile set from the paintings (see "Tiles") |
| `list_tile_sets`, `look_at_tiles` | the sets with their marks, your notes and your yes; one step or one spot, enlarged |
| `open_tiles` | a picture of a set opened in the editor, to mend single pixels with `draw` |
| `change_tile_room`, `place_decor` | lays blocks in the test room, and decor over them |
| `answer_tile_note`, `export_tiles` | answers a note of yours; writes the game's files, never over others unless told to |
| `list_scenes`, `new_scene`, `remove_scene` | the scenes (see "Scenes"); makes one; removes one the agent made itself |
| `look_at_scene` | a scene or a part of it, enlarged, with its layers, zones and open notes |
| `change_scene` | all you can do with layers: add, move, order, swap, copy, group, hide, lock, scroll speed, make pixel art, put on a colour set, and notes and zones |
| `open_scene_picture` | a layer's picture opened in the editor, to mend its pixels with `draw` |
| `undo_scene`, `export_scene` | takes back its own last change; writes the files for a game |
| `list_colour_sets`, `make_colour_set` | the colour sets; makes one from pictures, a scene or a tile set (see "Colour sets") |
| `review_scene` | the reviewer looks at a part of a scene and leaves notes; it works once the reviewer is on |

After each `draw`, `undo` and `redo` the agent gets the changed part before and after, and the whole
picture, so it can judge its work and fix it. With several windows open, it draws in the one used
last. An editor on another port needs `--port` in `.mcp.json`.

The MCP program talks to the editor's server, which passes each command to the window and its
answer back. All but the pictures sent to the reviewer stays on this computer, and other websites are
refused. A server with a
password (`PIXELIZE_PASSWORD`, so Railway too) has these tools switched off.

## Character Studio

Open [Characters](http://127.0.0.1:8791/#characters) in the top bar. Try **Scout → Walk → Play**
in an empty library, or use **New character** to start an empty Idle animation.

![Scout walk with a fireball attached on frame two](examples/scout-walk.gif)

1. Choose a square frame size (8–128 pixels), one to 32 frames and one, four or eight
   directions. **＋ Animation** adds a named state. Templates suggest frame counts and
   looping. The poses start blank. Each direction has its own layer stack.
2. **Import PNG into layer** accepts a matching single frame or a full horizontal strip.
   **Edit pixels** opens the selected layer in the editor. Return to Characters for the
   composite. Changes, including decisions in AI review, update the linked layer.
3. Choose a frame to set duration, event and optional hitbox or hurtbox. The blue line
   marks ground and the red cross marks the pivot. Both use top-left coordinates.
   Set a reference frame or use the editor reference panel. **Check consistency** gives
   visual hints based on pixel bounds, ground alignment and upper silhouette width.
4. Under **AI protection**, lock a layer, preserve alpha with **Lock silhouette**, or
   protect a rectangle on every frame of the selected layer. The palette lock takes
   the current layer colours. Use the editor's review controls for multiple passes.
5. Open **VFX attachment**, search My VFX or the installed effect packs, choose a
   starting frame and select **Start on current frame**. Set X/Y offsets in pixels.
   Each direction has one attachment. The preview fits it to the frame, samples
   it at the character's frame times and clips at frame boundaries. Reattach to
   pick up later changes to the source effect.
6. **Character ZIP** exports all directions as composited PNG strips, individual
   frames, animation JSON, Aseprite-style JSON, Godot SpriteFrames resources and
   Unity sprite metadata JSON. Keep each strip alongside its metadata. Unity needs
   an importer. PNG, GIF and WebP in the menu export just the current direction.

The editable library lives in IndexedDB in this browser on this origin. ZIP files
contain game assets and metadata. Keep the editable browser data to retain layers.
Use the same window for concurrent agents. Separate windows can have stale copies.

Both agents can use `list_characters`, `new_character`, `open_character` and
`look_at_character`. Open the target layer first, then use `edit_frame` with a single
row and one-based column. Use `find_character_vfx` and `attach_character_vfx` to
place an effect. Existing attachments require explicit replacement.

## VFX, references and review passes

![Fire, sparks, smoke and lightning generated by VFX studio](examples/vfx.gif)

Open [VFX Studio](http://127.0.0.1:8791/#vfx) next to Scenes in the top bar.

- **Blank animation** opens a transparent sheet with every frame available, including
  empty ones. Choose a frame size, 4–16 frames, playback mode and FPS, then **Open in editor**.
- **Particle designer** previews changes to motion, shape, colour, trails and glow.
  Try the eight presets or shuffle the particles. Select any preview frame to pause.
  Open in editor to paint the result. P toggles playback and F toggles the sheet.
- **Save to My VFX** stores the adjustable design in this browser on this origin.
  Select it again to change it, or use **Duplicate** to save a separate copy.
  **Save current editor sheet** stores painted pixels and frame timings for one
  row of 4–16 square cells at 16, 32, 48 or 64 pixels. Export a copy for backup.
- Both agents can use `save_vfx` to register a named design or an edited picture,
  `list_vfx` to discover designs, and `create_vfx` with effect `saved` and a name
  to open a copy. Use distinct agent names and the same editor window.

- **Reference image** attaches a local picture to the current tab. The editor keeps
  a preview up to 1024 pixels per side. Both agents can request it with `inspect_studio`.
- **AI locks & review** protects a marquee selection (M) from editor agent strokes.
  Lock palette limits agent colours to the visible RGB colours at that moment.
  Erasing remains available outside protected rectangles. You can still paint by hand.
- Click **Start reviewing AI edits** before asking for a change. Edits appear live.
  Compare one pass or all passes. Enter a note and click **Start next pass**, then
  ask Codex or Claude to inspect the picture again. The note does not start an agent.
  Reject the latest pass to keep earlier work, reject all, or accept all. Rejection
  preserves pixels whose values differ from the last AI edit. Each pass covers
  all agents on this picture, up to 500,000 distinct pixels. Review covers pixel
  edits in the editor, not files, external scene updates or frame timing.
- **Checks & animation export** flags isolated pixels, partial alpha, palette
  violations and changes in baseline, centre or height across the playback loop.
  Click an example to inspect it. Deliberate motion and particles can trigger warnings.
  With Frames open, export the selected sequence as GIF, lossless animated WebP,
  or a ZIP containing the full PNG sheet and a JSON list of frame bounds and
  durations in milliseconds. GIF has binary transparency and 10 ms timing precision.
  Exports support up to 512 frames and 4096 pixels per sheet side.

Codex and Claude share `create_vfx`, `inspect_studio`, `show_cursor` and
`export_animation`. Give each agent a distinct name. Looking at an area or
drawing marks its location. A cursor expires after four minutes of inactivity.
Use `show_cursor` without an area to clear your own mark. Animation export takes
a new absolute file path ending in `.gif`, `.webp` or `.zip`.

## Before and after an agent's work

When an agent draws on a picture, each step is drawn in over a second or two, so you can follow it.
A mark with its name shows where it looks and what it drew last. A bar over the canvas counts the
pixels that changed and has Before, Both and After (C changes between the two). Both has a line you
can drag. Press the words in the bar to go to the place. Before is the picture as it was when the
agent began, or when it was last reviewed. It is not kept through a reload.

## The reviewer

Claude looks at a picture beside art you already like, marks the places to fix and says how to fix
each. It gives no score, and you have the last word. It is off until you turn it on, and your Claude
API credit pays for it: about 10 cents a review.

Sign in once, then start Pixelize with the reviewer:

```bash
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
```

```bash
uv run --extra reviewer pixelize-app --reviewer
```

- **You** press Review (the magnifier in the options bar, or the Review panel). It reviews the
  selected part, or else the frame or picture that shows. Press a place in the panel to go to its
  mark. The marks stay while you mend the art, until you press Clear marks, review again or reload.
- **Fix it** is above the places in the panel. Claude mends the place you chose, or all of them, and
  you see each stroke while Claude writes it. It gets only the part that was reviewed, so the other frames stay as
  they are. Stop ends it, and a drawing that was only half done goes back; Undo takes the whole fix back in one step. It never starts by itself, and
  stops at about 100 cents. One small place costs about 5 cents, a long list 50 or more.
- **A part you mark yourself:** choose the Select tool, drag a box round what looks off, and press Fix with
  Claude. Say what is wrong, or leave it empty. No review is needed first. Claude sees the art around the
  part, and only the part can change.
- **While Claude fixes**, a mark on the canvas shows the place it works on, and the view goes there. The
  panel says what it thinks about and does, in its own words, with a clock, and gives each place its state. A place that
  changed shows small before and after pictures.
- **Many at once:** up to 4 places of one picture are fixed at the same time, each by a Claude of its own;
  places that touch go to the same one, so no two draw on the same pixels. Each picture has its own fix,
  so start one, go to the next tab and start that one too. All pictures together have 8 at work, and the
  rest waits. A tab with a blinking mark has an agent at work.
- **Agents** call `review` when they think their art is done, at most 3 times for one art.
- **A scene** is reviewed too: press the magnifier over it. Claude looks at the part you see, and what it
  finds becomes notes in the scene, for you and for agents (`review_scene`). Zoom to one or two game
  screens for the best look. A new review takes the place of its own open notes there.
- **What it knows** is in `src/pixelize/reviewer/style/`: `style.md` holds the rules, and each PNG
  there is art you like. Change the words, or put in and take out pictures; the next review uses them.
- **Which model:** always Claude Opus 5.6 with high effort (`src/pixelize/reviewer/claude.py`); the panel
  names it after each review. No other model steps in: if its safety check stops a review by mistake,
  the panel says so.
- **What goes out:** the reviewed or mended picture, what it is called and that folder go to Anthropic, which
  keeps them up to 30 days. Nothing goes out unless a review or a fix is asked for.
- **Limits:** a picture past about 1800 pixels a side is reviewed a part at a time. A server with a
  password never reviews.

When the credit is used up, a review says so and the rest works as before. To turn it off, start
Pixelize without `--reviewer`. To remove it for good, delete `src/pixelize/reviewer/`: nothing else
needs it, and its tests are then skipped.

## The Agents page

Press Agents in the menu bar, or open http://127.0.0.1:8791/#agents, to watch every agent at work: a
card for each, with its art as it is now, its state (working, quiet, waiting, done, stuck) and its
earlier art. A card changes the moment its agent does. Press the art to
watch it live in the editor, with the zoom, the frames and every tool. The tab has a mark while it is
live, and goes with the agent from one art to the next; an earlier art stays that one.

In the editor, a row under the tabs holds all the pictures of that agent. Press one to see it, or go
to the one before or after with `[` and `]`. It shows in the same tab, so tabs do not pile up; a
picture you drew on, or had reviewed, keeps its tab, and the next one gets its own. Your own
first change makes the picture yours: it then no longer follows the agent, and the agent's own file
stays as it is until you export.

These show there without being asked:

- what Claude draws with the tools above,
- each picture that the `pixelize` command, or `pixelize()` in a Python script, makes for Claude Code.
  Your own runs stay off the page.

An agent is named after its project's folder (a worktree `neak-pean` is "Neak pean"). When several
agents share a folder, give each its own name, in `PIXELIZE_AGENT` or in the tools' `agent`:

```bash
PIXELIZE_AGENT="Temple tiles" uv run pixelize temple.png
```

Art that never goes through Pixelize can be shown too, from a shell or from Python:

```bash
uv run pixelize-show boss.png --agent "Bosses" --state waiting --note "Which mane?"
```

```python
from pixelize import show

show(image, "Boss Singha, walk")  # only when an agent runs it
```

The page keeps each agent's last 40 pictures for 7 days, through a restart too (see "What is kept").
Art is never held up: with Pixelize closed, it waits on disk and shows at the next start. An app on another port needs
`PIXELIZE_PORT`. A server with a password has no Agents page.

## Tiles

Press Tiles in the menu bar, or open http://127.0.0.1:8791/#tiles, to make ground tiles for a game:
paintings go in, a full tile set comes out, and you see it at once in a test room before anything is
built with it. The art always comes from the paintings. The code only cuts, joins and lays out; the final pixels and
colours are Pixelize's, with all pieces on one sheet, so they share one small set of colours.

**The paintings.** New tile set asks for one of these, and Copy words gives the text to ask a painter with:

- **A pattern** (best): one block painted whole with its own dark outline and round corners, a square with a window
  in it for the inner corners, and a strip of grass or other cover by itself, all on magenta.
- **A wall and its edges**: a large wall (2048 by 900 pixels or more, or it shows where it starts again), and on magenta a long top, a long underside and two ends.
- **Decor** (as well): plants, stones and roots, apart from each other on magenta.

**The bar** has all there is to press: the set, five steps (keys 1 to 5), closer and back (+ and −), Circle (C), Edit
(E), Build in the room (B), Notes, More, and one main button that goes on to the next step (⌘↩). A press on the picture looks
closer too, and ⇧ steps back. More has the settings: the material, the tile (16 or 32 pixels; 32 takes about four
times as long), the colours and the tone.

**Look at the first four steps with care:** paintings, cut pieces, pixel pieces, tiles. What is lost there is lost in
every tile. A cut runs in the dark between two stones, never through a stone. A red number on a step says how many
spots to check: a painting that runs off its picture, a stone cut straight, pixels that are missing, pink that is
left, or a painted colour that is lost.

**The test room** has what a level has: steps of half a block and more, a cliff, a ceiling, a hole, thin and thick
ledges, a pillar, a bridge end, water and a long wall. Build shows what to lay: a whole block of 3 by 3, a bare one
without grass, single blocks, and each decor piece, which stands on the ground near it. You and an agent
change the same room.

**Marks** in the room show where something looks wrong, and say it in a few words: a gap at a wall, a slab that ends at a
slant, a broken end, a stone that comes again too soon, a seam, a ruler-straight edge, a plastic look, loose pixels,
too many colours, a walk line that is not bright. There is no score. Circle a spot in any step to leave a note; the agent
reads it and answers. Only you can say yes, on the page, and new tiles need a new yes.

**Mend single pixels** in the editor. Press Edit (E) and the picture opens as a tab at the same spot, with every tool of
the editor and the set's own colours in the palette. Draw where you see the fault, in the test room too: Pixelize finds
the tile pixel under it, and changes it in every tile and every place that shows it. Each stroke is saved by itself,
undo takes it back everywhere, and Tiles goes back to the page. An agent does the same with `open_tiles` and `draw`,
also while you draw: each sees the other's strokes at once, and undo takes back only what was drawn in that tab. The changes stay
when the set is made again, where the same art is still there; the page says how many no longer fit. A changed set
needs a new yes. A set made by an older Pixelize must be made again once before it can be changed.

**The files** have the names and layout that Steel & Dust 2 reads for a strip kit: `kit-`, `mat-`, `fill-`
and `fringe-<name>.png`. A pattern gives more: `bare-kit-`, `bare-mat-`, `cover-` and `corner-<name>.png`, and decor
gives `decor-<name>.png` with a `.json` that says where each piece is and lies.

**Where the room differs from the game:** the game does not lay the whole corner stones yet, upper or lower, nor lets the grass
run in softly at a wall (As the game now shows the room without them). Water is a flat colour, and the bridge
and the back walls wear the same set. The shades of deep ground are found from the wall unless you give them.

An agent changes its own sets and
yours, never another agent's. A server with a password has no Tiles page.

## Scenes

Press Scenes in the menu bar, or open http://127.0.0.1:8791/#scenes, to lay real game art on a canvas and see how it
looks together, before it goes into a game. A scene is one zone, or a whole mission in one wide canvas. You and
several agents can work on the same scene at once.

**Layers.** Each picture you drop, paste or add is a layer with a name you choose. The list shows them from the front
to the back: drag a row to change that, double press its name to rename it, and hide or lock it with the buttons
beside it. ⌥drag copies a layer, ⌘D lays a copy right beside it, ⌘G makes a group, and arrows move by one pixel (⇧: eight).
Every button says what it does and its key when you rest on it.

**Mend a picture.** Double press a layer and its picture opens in the editor with all its tools. Each stroke shows in the
scene at once, on every layer with that picture. Give this one its own picture parts one from the others. Swap shows another
picture at the same place. A painting has a red tag until Make pixel art gives it its size and colours.

**The game screen** is the yellow frame: what a player sees at once. Drag its name to move it, and stand your hero in it (More)
to judge sizes. The hero is a guide: he is never exported. Zones are names along the canvas to find your way.

**Scroll view** (P) shows the scene as the game does: only the game screen, big. Drag it, use the arrows, or press Space to let
it play. Each layer moves by its own speed, which you set at the layer: 1 for the ground, about 0.1 for far trees, 0.03 for the
sky, more than 1 for what stands in front. A layer moves on the screen by the camera's x times its speed. From x says where
a layer begins to be the one that shows, such as the sky of the second zone. Repeat sideways lays it again and again.
Agents set the same, and see and review the screen at any place.

**Notes.** Press N and drag a box round a bad spot. Agents read it, mend it and answer. The reviewer leaves its notes there too.

**Undo** takes back only what you did, also in a picture another drew on since. More has an entry to take back an agent's last
change.

**Export files** (More) gives a zip: `scene.json` with the place of every layer from the back to the front, the pictures, and
`scene.png`. Each layer has its speed, start and repeat there too. Light, water and motion come in the game. No game reads `scene.json` by itself yet. A server with a password has no Scenes page.

## Colour sets

A zone looks of one piece when all its art uses the same colours. The Layers list says how many a scene uses in all. To
share them:

1. **Make a set** from art you like: More > Colour sets on the Scenes page makes one from the scene. An agent can also make
   one from picture files or a tile set. The most alike colours become one until so many are left.
2. **Use it.** The set stands in the lists of the Pixelize panel, Make pixel art, New tile set and a tile set's settings, and in
   `--palette`. More > Put on a colour set moves finished art of a scene onto it; no pixel moves, and Undo takes it back.
3. **Extra colours** let one picture add a few that the set has nothing like, such as the greens of a plant in a set of stone.

Each set is one file, `~/.pixelize/8791/palettes/<name>.hex`, which Aseprite and Lospec read too. A new version of a set changes
no art already made. A tile set made again with other colours loses the pixels mended by hand, so choose the set before you
mend. Only you can remove one. A server with a password keeps none.

## On a phone or a server

To open it on other computers, give it a password and listen on every address. Any name goes with
the password; it refuses to start without one.

```bash
PIXELIZE_PASSWORD='a long password' uv run pixelize-app --host 0.0.0.0 --no-browser
```

A phone on the same Wi-Fi then opens `http://<this computer's address>:8791`. The pictures travel
to this computer to be pixelized, and nothing keeps them after the answer.

`Dockerfile` runs it the same way on a host such as Railway, on the port the host gives in `PORT`.
To put it on Railway:

1. New project > Deploy from GitHub repo > this repository.
2. In the service's Settings, set Root Directory to `/pixelize` (Railway builds the `Dockerfile`
   it finds there), Watch Paths to `/pixelize/**`, and Healthcheck Path to `/api/health`.
3. In Variables, add `PIXELIZE_PASSWORD`. Railway sets `PORT` itself.
4. In Settings > Networking, press Generate Domain, and open that address on the phone.

On Railway the pictures go to Railway's server and back over HTTPS; the server keeps none of them.

## In Python

```python
from PIL import Image

from pixelize import Colours, Options, pixelize

result = pixelize(Image.open("temple.png"), Options(colours=Colours("pico-8", 16)))
result.image.save("temple-pixel.png")
print(result.image.size, result.pixel)  # (225, 230) 4.5: the size of the picture's own pixels, or None
```

The training part uses the same package for the sprite snap of Create and Rotate.

## Tests

```bash
uv run pytest      # the pixelizer and the editor's server
uv run --extra reviewer pytest  # the reviewer too, against a pretend Claude: no credit is spent
npm test           # the editor's own code, on Node's test runner, with nothing to install
```

The tile tests draw small paintings of their own (`tests/tile_art.py`), so they need no art of a game.

`tests/unit/` for the plain functions, `tests/integration/` for whole pictures and the command,
`tests/regression/` for the pictures that once came out wrong (Krea's drifting pixels, ChatGPT's
village and tileset, finished sprites that shrank).
