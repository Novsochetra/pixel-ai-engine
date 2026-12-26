import { layerOf } from './decode.js';
import { byId } from './dom.js';
import { pause } from './player/playback.js';
import { chooseFrameAt, shownRect } from './player/sheet.js';
import { box } from './stage.js';
import { activeDoc, changed } from './store.js';
import { settleView } from './zoom-motion.js';

const canvas = byId('navigator');
const context = canvas.getContext('2d');

function fitted(doc) {
  const width = canvas.clientWidth;
  const height = canvas.clientHeight;
  const scale = Math.min(width / doc.pixels.width, height / doc.pixels.height);

  return { scale, x: (width - doc.pixels.width * scale) / 2, y: (height - doc.pixels.height * scale) / 2 };
}

// The whole picture small, with a frame round the part the canvas shows.
export function drawNavigator() {
  const ratio = window.devicePixelRatio || 1;
  canvas.width = Math.round(canvas.clientWidth * ratio);
  canvas.height = Math.round(canvas.clientHeight * ratio);
  context.setTransform(ratio, 0, 0, ratio, 0, 0);
  const doc = activeDoc();
  if (!doc?.pixels || !doc.view) {
    return;
  }

  const fit = fitted(doc);
  doc.layer ??= layerOf(doc.pixels);
  context.imageSmoothingEnabled = false;
  context.drawImage(doc.layer, fit.x, fit.y, doc.pixels.width * fit.scale, doc.pixels.height * fit.scale);
  context.strokeStyle = getComputedStyle(document.documentElement).getPropertyValue('--accent');
  context.lineWidth = 1.5;
  const frame = visibleFrame(doc, fit);
  context.strokeRect(frame.x, frame.y, frame.width, frame.height);
}

// The part of the picture the canvas shows, cut to the picture: at a small zoom it is all of it.
function visibleFrame(doc, fit) {
  const { width, height } = box();
  const { view: { x, y, zoom } } = doc;
  const shown = shownRect(doc);
  const left = shown.x + Math.max(0, -x / zoom);
  const top = shown.y + Math.max(0, -y / zoom);
  const right = shown.x + Math.min(shown.width, (width - x) / zoom);
  const bottom = shown.y + Math.min(shown.height, (height - y) / zoom);

  return {
    x: fit.x + left * fit.scale,
    y: fit.y + top * fit.scale,
    width: Math.max(0, right - left) * fit.scale,
    height: Math.max(0, bottom - top) * fit.scale,
  };
}

// A click in the navigator moves the canvas to centre on that point, or goes to the frame there.
canvas.addEventListener('pointerdown', (event) => {
  const doc = activeDoc();
  if (!doc?.view) {
    return;
  }

  settleView();
  const fit = fitted(doc);
  const bounds = canvas.getBoundingClientRect();
  const pixelX = (event.clientX - bounds.left - fit.x) / fit.scale;
  const pixelY = (event.clientY - bounds.top - fit.y) / fit.scale;
  if (doc.sheet) {
    pause();
    chooseFrameAt(doc, pixelX, pixelY);
    changed();

    return;
  }

  const shown = box();
  doc.view = { ...doc.view, x: Math.round(shown.width / 2 - pixelX * doc.view.zoom), y: Math.round(shown.height / 2 - pixelY * doc.view.zoom) };
  changed();
});
