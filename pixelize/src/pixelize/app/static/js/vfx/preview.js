import { layerOf } from '../decode.js';
import { byId, el } from '../dom.js';
import { state } from '../store.js';

let current;
let timer;
let index = 0;
let playing = false;

export function cell(sheet, i, width = sheet.height) {
  const height = sheet.height;
  const canvas = el('canvas', { width, height });
  canvas.getContext('2d').drawImage(sheet, i * width, 0, width, height, 0, 0, width, height);
  return canvas;
}

function show(i) {
  index = i;
  const canvas = byId('fx-preview');
  const frames = byId('fx-strip').children;
  const { count } = current;
  const frame = frames[i].firstChild;
  canvas.width = frame.width;
  canvas.height = frame.height;
  canvas.getContext('2d').drawImage(frame, 0, 0);
  const strip = byId('fx-strip');
  const left = frames[i].offsetLeft - frames[0].offsetLeft;
  if (left < strip.scrollLeft || left + 68 > strip.scrollLeft + strip.clientWidth) strip.scrollLeft = left;
  byId('fx-position').textContent = `Frame ${i + 1} / ${count}`;
  for (const button of frames) button.setAttribute('aria-pressed', String(button === frames[i]));
}

export function play(run) {
  clearTimeout(timer);
  playing = run && state.page === 'vfx';
  byId('fx-play').textContent = playing ? 'Pause' : 'Play';
  if (!playing) return;
  if (index === current.count - 1 && !current.loop) show(0);
  tick();
}

function tick() {
  timer = setTimeout(() => {
    if (state.page !== 'vfx' || (!current.loop && index === current.count - 1)) {
      play(false);
      return;
    }
    show((index + 1) % current.count);
    tick();
  }, current.ms?.[index] ?? 1000 / current.fps);
}

function dimensions(recipe) {
  return { width: recipe.width ?? recipe.size, height: recipe.height ?? recipe.size };
}

function infoText(recipe, width, height) {
  if (recipe.effect === 'pack') {
    return `${width} × ${height} px · ${recipe.count} frames · ${Math.round(recipe.fps)} fps`;
  }

  return `${width} × ${height} px · ${recipe.ms ? 'Custom timing' : recipe.fps + ' fps'}`;
}

export function preview(d, pixels) {
  current = d;
  const sheet = layerOf(pixels);
  const { width, height } = dimensions(d);
  const frames = Array.from({ length: d.count }, (_, i) => el('button', {
    'aria-label': `Preview frame ${i + 1}`, onClick: () => {
      play(false);
      show(i);
    },
  }, cell(sheet, i, width)));
  byId('fx-strip').replaceChildren(...frames);
  byId('fx-hint').hidden = d.effect !== 'blank';
  byId('fx-info').textContent = infoText(d, width, height);
  byId('fx-play').onclick = () => play(!playing);
  byId('fx-play').disabled = d.effect === 'blank';
  show(0);
  play(d.effect !== 'blank');
}
