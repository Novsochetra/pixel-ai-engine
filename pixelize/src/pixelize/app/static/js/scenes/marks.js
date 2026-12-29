import { byId } from '../dom.js';
import { boxOf, canvasOf, chosenLayers } from './facts.js';
import { model } from './model.js';
import { frameShown, isNoteShown, placed, signsOf } from './tags.js';

// What lies over the art: the edge of the scene, the game's screen, the zones, the notes and what is chosen.

export const shown = { signs: [] };

const FONT = '600 11px Inter, sans-serif';
const DASH = [5, 4];

const colours = () => {
  const styles = getComputedStyle(byId('scenes-page'));

  return (name) => styles.getPropertyValue(`--scene-${name}`);
};

function rectOf({ left, top, right, bottom }, { x, y, zoom } = model.view) {
  const [low, high] = [Math.round(x + left * zoom), Math.round(y + top * zoom)];

  return [low - 0.5, high - 0.5, Math.round(x + right * zoom) - low + 1, Math.round(y + bottom * zoom) - high + 1];
}

// A dark line beside the bright one, so it shows on any art.
function outline(context, box, colour, { dash = [], view = model.view } = {}) {
  const [x, y, width, height] = rectOf(box, view);
  context.setLineDash([]);
  context.strokeStyle = 'rgb(0 0 0 / 70%)';
  context.strokeRect(x - 1, y - 1, width + 2, height + 2);
  context.setLineDash(dash);
  context.strokeStyle = colour;
  context.strokeRect(x, y, width, height);
  context.setLineDash([]);
}

const moved = ({ left, top, right, bottom }, [across, down]) => ({ left: left + across, top: top + down, right: right + across, bottom: bottom + down });

function drawChosen(context, scene, colour) {
  const by = model.drag?.by ?? [0, 0];
  chosenLayers(scene, model.selected).forEach((layer) => outline(context, moved(boxOf(scene, layer), by), colour));
}

function drawZones(context, scene, colour) {
  context.strokeStyle = colour;
  for (const { x } of shown.signs.filter(({ kind }) => kind === 'mark')) {
    const at = Math.round(model.view.x + x * model.view.zoom) + 0.5;
    context.beginPath();
    context.moveTo(at, 0);
    context.lineTo(at, context.canvas.clientHeight);
    context.stroke();
  }
}

function drawSigns(context, colour) {
  context.textBaseline = 'middle';
  for (const { kind, text, left, top, width, height } of shown.signs) {
    context.fillStyle = colour(kind);
    context.fillRect(left, top, width, height);
    context.fillStyle = colour('on-sign');
    context.fillText(text, left + 6, top + height / 2 + 1);
  }
}

const noteBox = ([left, top, right, bottom]) => ({ left, top, right, bottom });

function drawNotes(context, scene, colour) {
  scene.notes.filter((note) => isNoteShown(note, model.note))
    .forEach(({ id, box }) => outline(context, noteBox(box), colour('note'), { dash: id === model.note ? [] : DASH }));
}

// A spot that looked wrong while the scene scrolled shows only with the screen where it was then.
export function drawScrollNotes(context, scene, view) {
  const colour = colours();
  context.lineWidth = 1;
  scene.notes.filter(({ id, scroll, is_done: isDone }) => scroll === model.scroll.at && (!isDone || id === model.note))
    .forEach(({ box }) => outline(context, noteBox(box), colour('note'), { view }));
}

export function drawMarks(context, scene) {
  const colour = colours();
  context.lineWidth = 1;
  context.font = FONT;
  shown.signs = signsOf(scene, model).map((sign) => placed(sign, model.view, (text) => context.measureText(text).width));
  context.strokeStyle = colour('edge');
  context.strokeRect(...rectOf(canvasOf(scene)));
  drawZones(context, scene, colour('mark'));
  if (scene.is_frame_shown) {
    outline(context, frameShown(scene, model.pulled), colour('frame'));
  }

  drawNotes(context, scene, colour);
  drawChosen(context, scene, colour('chosen'));
  if (model.marquee ?? model.draft) {
    outline(context, model.marquee ?? model.draft, colour(model.tool === 'note' ? 'note' : 'chosen'), { dash: DASH });
  }

  drawSigns(context, colour);
}
