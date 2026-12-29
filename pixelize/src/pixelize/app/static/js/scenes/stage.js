import { drawChecker } from '../checker.js';
import { byId } from '../dom.js';
import { oncePerFrame } from '../frames.js';
import { showScreen } from './camera.js';
import { boxInView, canvasOf, isChosen, isHidden, pictureOf } from './facts.js';
import { imageOf } from './images.js';
import { drawMarks, drawScrollNotes } from './marks.js';
import { model } from './model.js';
import { screenAt, screenView } from './screen-view.js';
import { layOf, placesOf } from './scroll.js';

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

// Where a layer is now: where it lies, or where the hand has it. A copy leaves the first where it was.
function layersNow(layer) {
  if (!model.drag || !isChosen(model.selected, layer)) {
    return [layer];
  }

  const [right, down] = model.drag.by;
  const moved = { ...layer, x: layer.x + right, y: layer.y + down };

  return model.drag.isCopy ? [layer, moved] : [moved];
}

function boxesOf(scene, layer, seen, lay) {
  const { width, height } = pictureOf(scene, layer);

  return layersNow(layer).filter(({ y }) => y < seen.bottom && y + height > seen.top)
    .flatMap((now) => placesOf(now, width, [seen.left, seen.right], lay).map(({ x, span }) => ({ left: x, top: now.y, right: x + width, bottom: now.y + height, span })));
}

// A picture that goes on sideways ends where its zone does.
function drawPlace(context, image, { box, layer, view, ratio }) {
  const rect = onScreen(box, view, ratio);
  if (!layer.is_repeated) {
    drawImage(context, image, rect, layer.is_mirrored);

    return;
  }

  const part = onScreen({ ...box, left: box.span[0], right: box.span[1] }, view, ratio);
  context.save();
  context.beginPath();
  context.rect(part.x, part.y, part.width, part.height);
  context.clip();
  drawImage(context, image, rect, layer.is_mirrored);
  context.restore();
}

function drawLayers(context, scene, { view, ratio, seen, lay }) {
  for (const layer of scene.layers) {
    const boxes = isHidden(scene, layer) ? [] : boxesOf(scene, layer, seen, lay);
    const image = boxes.length && imageOf(scene, pictureOf(scene, layer), drawStage);
    if (image) {
      boxes.forEach((box) => drawPlace(context, image, { box, layer, view, ratio }));
    }
  }
}

function paintStill(context, scene, ratio) {
  const { view } = model;
  const seen = boxInView(view, { width: context.canvas.width / ratio, height: context.canvas.height / ratio });
  drawChecker(context, onScreen(canvasOf(scene), view, ratio));
  context.imageSmoothingEnabled = view.zoom < 1;
  drawLayers(context, scene, { view, ratio, seen, lay: layOf(scene) });
  context.setTransform(ratio, 0, 0, ratio, 0, 0);
  drawMarks(context, scene);
}

function paintScrolled(context, scene, ratio) {
  const { at } = model.scroll;
  const [view, seen] = [screenView(scene, at), screenAt(scene, at)];
  const { x, y, width, height } = onScreen(seen, view, ratio);
  context.save();
  context.beginPath();
  context.rect(x, y, width, height);
  context.clip();
  drawChecker(context, { x, y, width, height });
  context.imageSmoothingEnabled = view.zoom < 1;
  drawLayers(context, scene, { view, ratio, seen, lay: layOf(scene, at) });
  context.restore();
  context.setTransform(ratio, 0, 0, ratio, 0, 0);
  drawScrollNotes(context, scene, view);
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

  const show = model.scroll ? paintScrolled : paintStill;
  show(sized(canvas, ratio), scene, ratio);
}

export const drawStage = oncePerFrame(paint);
