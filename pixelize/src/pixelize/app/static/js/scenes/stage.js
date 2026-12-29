import { drawChecker } from '../checker.js';
import { byId } from '../dom.js';
import { oncePerFrame } from '../frames.js';
import { showScreen } from './camera.js';
import { boxInView, boxOf, canvasOf, isChosen, isHidden, meet, pictureOf } from './facts.js';
import { imageOf } from './images.js';
import { drawMarks } from './marks.js';
import { model } from './model.js';

// Edges are laid on the screen's own pixels, so two pieces that touch show no thin line between them at any zoom.
function onScreen({ left, top, right, bottom }, { x, y, zoom }, ratio) {
  const at = (from, value) => Math.round((from + value * zoom) * ratio);
  const [low, high] = [at(x, left), at(y, top)];

  return { x: low, y: high, width: at(x, right) - low, height: at(y, bottom) - high };
}

function sized(canvas, ratio) {
  const [width, height] = [canvas.clientWidth, canvas.clientHeight].map((side) => Math.round(side * ratio));
  if (canvas.width !== width || canvas.height !== height) {
    Object.assign(canvas, { width, height });
  }

  const context = canvas.getContext('2d');
  context.setTransform(1, 0, 0, 1, 0, 0);
  context.clearRect(0, 0, width, height);

  return context;
}

function drawImage(context, image, rect, isMirrored) {
  if (!isMirrored) {
    context.drawImage(image, rect.x, rect.y, rect.width, rect.height);

    return;
  }

  context.save();
  context.translate(rect.x + rect.width, rect.y);
  context.scale(-1, 1);
  context.drawImage(image, 0, 0, rect.width, rect.height);
  context.restore();
}

const movedBy = (box, [right, down]) => ({ left: box.left + right, top: box.top + down, right: box.right + right, bottom: box.bottom + down });

// Where a layer shows now: where it lies, or where the hand has it. A copy leaves the first where it was.
function boxesOf(scene, layer) {
  const box = boxOf(scene, layer);
  if (!model.drag || !isChosen(model.selected, layer)) {
    return [box];
  }

  const moved = movedBy(box, model.drag.by);

  return model.drag.isCopy ? [box, moved] : [moved];
}

function drawLayers(context, scene, view, ratio) {
  const seen = boxInView(view, { width: context.canvas.width / ratio, height: context.canvas.height / ratio });
  for (const layer of scene.layers) {
    const boxes = isHidden(scene, layer) ? [] : boxesOf(scene, layer).filter((box) => meet(box, seen));
    const image = boxes.length && imageOf(scene, pictureOf(scene, layer), drawStage);
    if (image) {
      boxes.forEach((box) => drawImage(context, image, onScreen(box, view, ratio), layer.is_mirrored));
    }
  }
}

function paint() {
  const canvas = byId('scenes-canvas');
  const ratio = window.devicePixelRatio || 1;
  const { scene } = model;
  if (!canvas.clientWidth || !scene) {
    return;
  }

  if (!model.view) {
    showScreen();

    return;
  }

  const context = sized(canvas, ratio);
  drawChecker(context, onScreen(canvasOf(scene), model.view, ratio));
  context.imageSmoothingEnabled = model.view.zoom < 1;
  drawLayers(context, scene, model.view, ratio);
  context.setTransform(ratio, 0, 0, ratio, 0, 0);
  drawMarks(context, scene);
}

export const drawStage = oncePerFrame(paint);
