import { drawChecker } from './checker.js';
import { layerOf } from './decode.js';
import { drawGrid } from './pixel-grid.js';
import { frameIndex, framesOf, shownRect } from './player/sheet.js';
import { drawMarquee } from './select/marquee.js';
import { activeDoc, state } from './store.js';
import { REPEATS, showsTiles, tileRects } from './tiles.js';
import { centred, fitZoom } from './view.js';

const canvas = document.getElementById('canvas');
const context = canvas.getContext('2d');
const ONION = 0.3;

// Each draws over the picture: overlay(context, doc, rect).
export const overlays = new Set();

export const box = () => ({ width: canvas.clientWidth, height: canvas.clientHeight });

export function fittedView(doc) {
  const { width, height } = box();
  const shown = shownRect(doc);
  const repeats = showsTiles(doc) ? REPEATS : 1;
  const zoom = fitZoom(shown.width * repeats, shown.height * repeats, width, height);

  return centred(shown.width, shown.height, width, height, zoom);
}

export function fitView(doc) {
  doc.view = fittedView(doc);
}

// `scale` is how much bigger than the pixel art its source is, as the original often is.
function drawPart(source, part, rect, scale = { x: 1, y: 1 }) {
  context.drawImage(source, part.x * scale.x, part.y * scale.y, part.width * scale.x, part.height * scale.y,
    rect.x, rect.y, rect.width, rect.height);
}

// The frame before shows faintly behind a resting one, so a foot that slides or a jump is seen.
function drawOnion(doc, rect) {
  const frames = framesOf(doc);
  context.globalAlpha = ONION;
  drawPart(doc.layer, frames.at(frameIndex(doc) - 1), rect);
  context.globalAlpha = 1;
}

function drawArt(doc, rect) {
  doc.layer ??= layerOf(doc.pixels);
  context.imageSmoothingEnabled = false;
  if (doc.sheet && state.onion && !state.playing && state.mode === 'pixel') {
    drawOnion(doc, rect);
  }

  drawPart(doc.layer, shownRect(doc), rect);
}

function drawPicture(doc, rect) {
  drawArt(doc, rect);
  if (state.mode === 'pixel') {
    return;
  }

  const shown = shownRect(doc);

  // The original is smoothed down to the same frame, so both line up pixel for pixel.
  const width = state.mode === 'split' ? rect.width * state.split : rect.width;
  context.save();
  context.beginPath();
  context.rect(rect.x, rect.y, width, rect.height);
  context.clip();
  context.imageSmoothingEnabled = true;
  drawPart(doc.original, shown, rect, { x: doc.original.width / doc.pixels.width, y: doc.original.height / doc.pixels.height });
  context.restore();
}

// The copies look just like the picture, with no grid: a line or a dimmed copy would hide the seam.
function drawTiles(doc, rect) {
  for (const tile of tileRects(rect)) {
    drawChecker(context, tile);
    drawArt(doc, tile);
  }
}

function drawMarks(doc, rect) {
  const { zoom } = doc.view;
  if (state.mode === 'split') {
    const x = Math.round(rect.x + rect.width * state.split);
    context.fillStyle = getComputedStyle(document.documentElement).getPropertyValue('--accent');
    context.fillRect(x - 1, rect.y, 2, rect.height);
    context.fillRect(x - 6, rect.y + rect.height / 2 - 14, 12, 28);
  }

  if (state.hover && zoom >= 2) {
    const shown = shownRect(doc);
    context.strokeStyle = 'rgb(255 255 255 / 80%)';
    context.strokeRect(rect.x + (state.hover.x - shown.x) * zoom + 0.5, rect.y + (state.hover.y - shown.y) * zoom + 0.5, zoom - 1, zoom - 1);
  }
}

export function draw() {
  const ratio = window.devicePixelRatio || 1;
  const { width, height } = box();
  canvas.width = Math.round(width * ratio);
  canvas.height = Math.round(height * ratio);
  context.setTransform(ratio, 0, 0, ratio, 0, 0);
  context.clearRect(0, 0, width, height);

  const doc = activeDoc();
  if (!doc?.pixels) {
    return;
  }

  if (!doc.view) {
    fitView(doc);
  }

  const { zoom, x, y } = doc.view;
  const shown = shownRect(doc);
  const rect = { x, y, width: shown.width * zoom, height: shown.height * zoom };
  if (showsTiles(doc)) {
    drawTiles(doc, rect);
  } else {
    drawChecker(context, rect);
    drawPicture(doc, rect);
  }

  if (state.grid && !showsTiles(doc)) {
    drawGrid(context, zoom, rect);
  }

  drawMarks(doc, rect);
  drawMarquee(context, doc, rect);
  for (const overlay of overlays) {
    overlay(context, doc, rect);
  }
}
