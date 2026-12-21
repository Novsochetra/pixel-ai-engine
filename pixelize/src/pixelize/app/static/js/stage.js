import { layerOf } from './decode.js';
import { activeDoc, state } from './store.js';
import { centred, fitZoom } from './view.js';

const canvas = document.getElementById('canvas');
const context = canvas.getContext('2d');
// The grid shows only where a pixel is big enough for its lines not to hide it.
const GRID_FROM_ZOOM = 6;
// It fades in on the way there, so it does not pop up in the middle of a zoom.
const GRID_FADES_FROM = 4;

let checker = null;
let checkerTheme = '';

function checkerPattern() {
  const tile = document.createElement('canvas');
  tile.width = tile.height = 16;
  const tileContext = tile.getContext('2d');
  const styles = getComputedStyle(document.documentElement);
  tileContext.fillStyle = styles.getPropertyValue('--checker-light');
  tileContext.fillRect(0, 0, 16, 16);
  tileContext.fillStyle = styles.getPropertyValue('--checker-dark');
  tileContext.fillRect(0, 0, 8, 8);
  tileContext.fillRect(8, 8, 8, 8);

  return context.createPattern(tile, 'repeat');
}

export const box = () => ({ width: canvas.clientWidth, height: canvas.clientHeight });

export function fittedView(doc) {
  const { width, height } = box();
  const zoom = fitZoom(doc.pixels.width, doc.pixels.height, width, height);

  return centred(doc.pixels.width, doc.pixels.height, width, height, zoom);
}

export function fitView(doc) {
  doc.view = fittedView(doc);
}

function drawPicture(doc, rect) {
  doc.layer ??= layerOf(doc.pixels);
  context.imageSmoothingEnabled = false;
  context.drawImage(doc.layer, rect.x, rect.y, rect.width, rect.height);
  if (state.mode === 'pixel') {
    return;
  }

  // The original is smoothed down to the same frame, so both line up pixel for pixel.
  const width = state.mode === 'split' ? rect.width * state.split : rect.width;
  context.save();
  context.beginPath();
  context.rect(rect.x, rect.y, width, rect.height);
  context.clip();
  context.imageSmoothingEnabled = true;
  context.drawImage(doc.original, rect.x, rect.y, rect.width, rect.height);
  context.restore();
}

function drawGrid(doc, rect) {
  const { zoom } = doc.view;
  const shown = Math.min(1, (zoom - GRID_FADES_FROM) / (GRID_FROM_ZOOM - GRID_FADES_FROM));
  context.strokeStyle = `rgb(255 255 255 / ${9 * shown}%)`;
  context.lineWidth = 1;
  context.beginPath();
  for (let x = 0; x <= doc.pixels.width; x += 1) {
    context.moveTo(rect.x + x * zoom + 0.5, rect.y);
    context.lineTo(rect.x + x * zoom + 0.5, rect.y + rect.height);
  }

  for (let y = 0; y <= doc.pixels.height; y += 1) {
    context.moveTo(rect.x, rect.y + y * zoom + 0.5);
    context.lineTo(rect.x + rect.width, rect.y + y * zoom + 0.5);
  }

  context.stroke();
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
    context.strokeStyle = 'rgb(255 255 255 / 80%)';
    context.strokeRect(rect.x + state.hover.x * zoom + 0.5, rect.y + state.hover.y * zoom + 0.5, zoom - 1, zoom - 1);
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
  const rect = { x, y, width: doc.pixels.width * zoom, height: doc.pixels.height * zoom };
  if (checkerTheme !== document.documentElement.dataset.theme) {
    checker = checkerPattern();
    checkerTheme = document.documentElement.dataset.theme;
  }

  context.fillStyle = checker;
  context.fillRect(rect.x, rect.y, rect.width, rect.height);
  drawPicture(doc, rect);
  if (state.grid && zoom > GRID_FADES_FROM) {
    drawGrid(doc, rect);
  }

  drawMarks(doc, rect);
}
