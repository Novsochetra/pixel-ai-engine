import { byId } from '../dom.js';
import { zoomAround, zoomIn, zoomOut } from '../view.js';
import { hintOf, isBuilding } from './bar-facts.js';
import { picturesOf, showsRoom, shownStep } from './facts.js';
import { chosenSet, model, tilesChanged } from './model.js';
import { canPolish } from './linked.js';
import { renderPalette } from './palette.js';
import { editPixels } from './polish-bar.js';
import { askTiles } from './requests.js';
import { setView, stageBox } from './stage.js';

function zoomBy(next) {
  if (model.view) {
    const { width, height } = stageBox();
    setView(zoomAround(model.view, next(model.view.zoom), width / 2, height / 2));
  }
}

export const lookCloser = () => zoomBy(zoomIn);
export const stepBack = () => zoomBy(zoomOut);

const hold = (tool) => tilesChanged({ tool, piece: 0, draft: null });

export const letGo = () => hold('move');
export const circle = () => hold(model.tool === 'circle' ? 'move' : 'circle');
export const build = () => hold(isBuilding(model.tool) ? 'move' : 'block');

export function renderTools() {
  const set = chosenSet();
  const isRoom = showsRoom(set, model.step);
  byId('tiles-circle').setAttribute('aria-pressed', String(model.tool === 'circle'));
  byId('tiles-build').setAttribute('aria-pressed', String(isRoom && isBuilding(model.tool)));
  byId('tiles-build').hidden = !isRoom;
  byId('tiles-edit').disabled = set.state !== 'ready' || !picturesOf(set, shownStep(set, model.step)).every(canPolish);
  byId('tiles-as-game').hidden = !isRoom || !set.as_game;

  byId('tiles-canvas').dataset.tool = isRoom || model.tool === 'circle' ? model.tool : 'move';
  const hint = hintOf(set, model);
  byId('tiles-hint').textContent = hint;
  byId('tiles-hint').hidden = !hint;
  renderPalette(isRoom && isBuilding(model.tool));
}

export function listenToTools() {
  byId('tiles-closer').addEventListener('click', lookCloser);
  byId('tiles-back').addEventListener('click', stepBack);
  byId('tiles-circle').addEventListener('click', circle);
  byId('tiles-build').addEventListener('click', build);
  byId('tiles-edit').addEventListener('click', editPixels);
  byId('tiles-as-game').addEventListener('click', () => askTiles('room', { set: chosenSet().number, as_game: false }));
}
