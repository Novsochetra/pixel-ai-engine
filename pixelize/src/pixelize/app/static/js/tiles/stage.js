import { drawChecker } from '../checker.js';
import { byId } from '../dom.js';
import { oncePerFrame } from '../frames.js';
import { isRoomStep, picturesOf, shownStep, showsRoom, stacked } from './facts.js';
import { drawGhost } from './ghost.js';
import { chosenSet, model } from './model.js';
import { placeOverlay } from './overlay.js';
import { pictureAt } from './pictures.js';
import { onStage } from './places.js';
import { pictureAddress } from './requests.js';
import { freeBox, startView, viewOf } from './start-view.js';

const kindOf = (step) => (isRoomStep(step) ? 'room' : step);

// The pictures on the canvas now. New ones take their place only when they have loaded, so nothing blinks.
let shown = null;
let wanted = '';

async function show(set, step) {
  const names = picturesOf(set, step);
  const addresses = names.map((name) => pictureAddress(set, name));
  const key = addresses.join();
  if (wanted === key) {
    return;
  }

  wanted = key;
  try {
    const images = await Promise.all(addresses.map(pictureAt));
    if (wanted === key) {
      const kind = kindOf(step);
      const isSame = shown?.set === set.number && shown.kind === kind;
      shown = { ...stacked(images, names), set: set.number, kind };
      model.view = isSame ? model.view : null;
      model.painted = [];
      drawStage();
    }
  } catch {
    wanted = '';
  }
}

export const stageBox = () => {
  const { clientWidth, clientHeight } = byId('tiles-canvas');

  return { width: clientWidth, height: clientHeight };
};

export function fitStage() {
  const box = stageBox();
  if (shown && box.width) {
    model.view = startView(shown, box);
  }
}

function aim() {
  const box = shown.kind === kindOf(model.target.step) && onStage(shown.placed, model.target);
  if (box) {
    model.view = viewOf(box, model.view.zoom, freeBox(stageBox(), byId('tiles-panel')));
    model.target = null;
  }
}

function drawPainted(context, { tile }) {
  const styles = getComputedStyle(document.documentElement);
  context.globalAlpha = 0.6;
  for (const { block, column, row } of model.painted) {
    context.fillStyle = styles.getPropertyValue(`--block-${block}`);
    context.fillRect(column * tile, (row * tile) / 2, tile, tile / 2);
  }

  context.globalAlpha = 1;
}

function sized(canvas) {
  const ratio = window.devicePixelRatio || 1;
  const { width, height } = stageBox();
  if (canvas.width !== Math.round(width * ratio) || canvas.height !== Math.round(height * ratio)) {
    canvas.width = Math.round(width * ratio);
    canvas.height = Math.round(height * ratio);
  }

  const context = canvas.getContext('2d');
  context.setTransform(ratio, 0, 0, ratio, 0, 0);
  context.clearRect(0, 0, width, height);

  return context;
}

function paint() {
  const set = chosenSet();
  const context = sized(byId('tiles-canvas'));
  // Until the picture of this set is there, the marks of the last one would lie over nothing.
  if (!shown || !set || shown.set !== set.number) {
    byId('tiles-overlay').hidden = true;

    return;
  }

  if (!model.view) {
    fitStage();
  }

  if (model.target && model.view) {
    aim();
  }

  const { view } = model;
  // A page that lies hidden has no size to fit to yet.
  if (!view) {
    return;
  }

  shown.placed.forEach(({ image, x, y }) =>
    drawChecker(context, { x: view.x + x * view.zoom, y: view.y + y * view.zoom, width: image.width * view.zoom, height: image.height * view.zoom }));
  context.translate(view.x, view.y);
  context.scale(view.zoom, view.zoom);
  context.imageSmoothingEnabled = view.zoom < 1;
  shown.placed.forEach(({ image, x, y }) => context.drawImage(image, x, y));
  drawPainted(context, set);
  if (showsRoom(set, model.step)) {
    drawGhost(context, set, drawStage);
  }

  placeOverlay(set, view, shown);
}

export const drawStage = oncePerFrame(paint);

export function showWhole() {
  fitStage();
  drawStage();
}

export function setView(view) {
  model.view = view;
  drawStage();
}

export function renderStage() {
  const set = chosenSet();
  show(set, shownStep(set, model.step));
  drawStage();
}
