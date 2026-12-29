import { brushed, brushOf } from './brushes.js';
import { decorSpot, placedAt } from './decor-facts.js';
import { blockAt } from './facts.js';
import { model } from './model.js';
import { pictureAt } from './pictures.js';
import { pictureAddress } from './requests.js';

// What the next press would do, drawn where the pointer is.

const decorImages = new Map();

function decorImage(set, onLoad) {
  const address = pictureAddress(set, 'decor');
  if (!decorImages.has(address)) {
    decorImages.clear();
    decorImages.set(address, null);
    pictureAt(address).then((image) => {
      decorImages.set(address, image);
      onLoad();
    }, () => decorImages.delete(address));
  }

  return decorImages.get(address);
}

function drawDecor(context, set, onLoad) {
  const image = decorImage(set, onLoad);
  const box = set.decor[model.piece - 1];
  if (image && box) {
    const [left, top, right, bottom] = box;
    const { x, y } = decorSpot(set, model.piece, model.hover);
    context.globalAlpha = 0.75;
    context.drawImage(image, left, top, right - left, bottom - top, x, y, right - left, bottom - top);
    context.globalAlpha = 1;
  }
}

function frame(context, [x, y, width, height]) {
  context.lineWidth = 2 / model.view.zoom;
  context.strokeStyle = getComputedStyle(document.documentElement).getPropertyValue('--circle');
  context.strokeRect(x, y, width, height);
}

function drawLifted(context, set) {
  const item = placedAt(set, model.hover);
  if (item) {
    const [left, top, right, bottom] = set.decor[item.piece - 1];
    frame(context, [item.x, item.y, right - left, bottom - top]);
  }
}

function drawBrush(context, set) {
  const block = blockAt(set, model.hover);
  const cells = block ? brushed(brushOf(model.tool), set, block) : [];
  if (cells.length) {
    const { tile } = set;
    const [first, last] = [cells[0], cells.at(-1)];
    frame(context, [first.column * tile, (first.row * tile) / 2, (last.column - first.column + 1) * tile, ((last.row - first.row + 1) * tile) / 2]);
  }
}

export function drawGhost(context, set, onLoad) {
  if (!model.hover) {
    return;
  }

  if (model.tool === 'decor') {
    drawDecor(context, set, onLoad);
  } else if (model.tool === 'air' && placedAt(set, model.hover)) {
    drawLifted(context, set);
  } else if (brushOf(model.tool)) {
    drawBrush(context, set);
  }
}

// Blocks just laid, until the room comes back with them.
export function drawPainted(context, { tile }) {
  const styles = getComputedStyle(document.documentElement);
  context.globalAlpha = 0.6;
  for (const { block, column, row } of model.painted) {
    context.fillStyle = styles.getPropertyValue(`--block-${block}`);
    context.fillRect(column * tile, (row * tile) / 2, tile, tile / 2);
  }

  context.globalAlpha = 1;
}
