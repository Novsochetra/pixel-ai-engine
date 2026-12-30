import { byId, el } from '../dom.js';
import { state } from '../store.js';
import { cell } from '../vfx/preview.js';
import { sheet } from './compose.js';
import { linked } from './link.js';

export const ui = (key) => byId('ch-' + key);
export const pick = (text, selected, action) => el('button', { class: 'pick', 'aria-pressed': String(selected), onClick: action }, text);
export const view = { ctx: null, index: 0, mode: null, timer: null };
let image;
let reference;

function guides(actor, frame) {
  const canvas = ui('guides');
  const side = canvas.width = canvas.height = actor.size * 10;
  const g = canvas.getContext('2d');
  if (!ui('guide').checked) return;
  g.lineWidth = 1.5;
  g.fillStyle = '#127fda';
  g.fillRect(0, actor.ground * 10 - 1, side, 2);
  g.fillStyle = '#ee4972';
  g.fillRect(actor.pivotX * 10 - 8, actor.pivotY * 10 - 1, 16, 2);
  g.fillRect(actor.pivotX * 10 - 1, actor.pivotY * 10 - 8, 2, 16);
  const rect = (box, colour) => {
    if (!box) return;
    g.strokeStyle = colour;
    g.strokeRect(box.x * 10, box.y * 10, box.width * 10, box.height * 10);
  };
  rect(frame.hit, '#e43746');
  rect(frame.hurt, '#14b483');
  rect(view.drag, '#ee952d');
  const { part } = view.ctx;
  for (const area of part.locks) {
    if (Math.floor(area.x / actor.size) === view.index) rect({ ...area, x: area.x % actor.size }, '#d53252');
  }
  for (const spot of linked(part)?.cursors?.values() ?? []) {
    if (spot.area && Math.floor(spot.area.x / actor.size) === view.index) rect({ ...spot.area, x: spot.area.x % actor.size }, '#a675ff');
  }
}

export function draw() {
  const { actor, track } = view.ctx;
  const { size } = actor;
  const canvas = ui('image');
  canvas.width = canvas.height = size;
  const g = canvas.getContext('2d');
  g.imageSmoothingEnabled = false;
  const frame = (i) => g.drawImage(image, i * size, 0, size, size, 0, 0, size, size);
  g.globalAlpha = 0.28;
  if (ui('onion').checked && view.index) frame(view.index - 1);
  if (ui('ref').checked && reference?.naturalWidth) g.drawImage(reference, 0, 0, size, size);
  g.globalAlpha = 1;
  frame(view.index);
  guides(actor, track.frames[view.index]);
}

export function display(index) {
  const { animation, track } = view.ctx;
  view.index = index;
  const frame = track.frames[index];
  ui('number').textContent = `${index + 1} / ${animation.count}`;
  ui('ms').value = frame.ms;
  ui('event').value = frame.event ?? '';
  const strip = ui('strip');
  [...strip.children].forEach((b, i) => b.setAttribute('aria-pressed', String(i === index)));
  const target = strip.children[index];
  if (target.offsetLeft < strip.scrollLeft + strip.offsetLeft || target.offsetLeft - strip.scrollLeft > strip.offsetLeft + strip.clientWidth - 74 || index === 0) {
    strip.scrollLeft = target.offsetLeft - strip.children[0].offsetLeft;
  }
  draw();
}

export function stop() {
  clearTimeout(view.timer);
  view.timer = null;
  ui('play').textContent = 'Play';
}

export function play() {
  if (view.timer) return stop();
  const { track } = view.ctx;
  const tick = () => {
    view.timer = setTimeout(() => {
      if (state.page !== 'characters' || (!track.loop && view.index === track.frames.length - 1)) return stop();
      display((view.index + 1) % track.frames.length);
      tick();
    }, track.frames[view.index].ms);
  };
  if (!track.loop && view.index === track.frames.length - 1) display(0);
  ui('play').textContent = 'Pause';
  tick();
}

export function rebuild() {
  const { actor, track } = view.ctx;
  image = sheet(view.ctx);
  ui('attached').textContent = track.effect ? `${track.effect.name} · from frame ${track.effect.start + 1}` : 'No effect attached';
  if (actor.reference?.url !== reference?.src) {
    reference = null;
    if (actor.reference) {
      reference = new Image();
      reference.onload = draw;
      reference.src = actor.reference.url;
    }
  }
  ui('strip').replaceChildren(...track.frames.map((frame, i) => {
    const b = pick(String(i + 1) + (frame.event ? ' •' : ''), i === view.index, () => {
      stop();
      display(i);
    });
    b.prepend(cell(image, i));
    return b;
  }));
  ui('warnings').replaceChildren();
  display(view.index);
}
