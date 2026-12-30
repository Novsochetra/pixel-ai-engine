import { remember, touched } from '../changes.js';
import { pixelsOf } from '../documents.js';
import { openPage } from '../pages.js';
import { lockPalette } from '../studio/guard.js';
import { attachment, listenEffects } from './effects.js';
import { buffer } from './model.js';
import { connect, refreshLinks } from './link.js';
import { notify, persist } from './storage.js';
import { draw, rebuild, stop, ui, view } from './view.js';

export const safe = (fn) => async () => {
  stop();
  try {
    await fn();
  } catch (error) {
    notify(error.message);
  }
};

function commit() {
  persist(view.ctx.actor);
  refreshLinks(view.ctx);
  rebuild();
}

async function importFile() {
  const { ctx, index } = view;
  const file = ui('file').files[0];
  if (!file) return;
  ui('file').value = '';
  const pixels = await pixelsOf(file);
  const { size } = ctx.actor;
  const width = size * ctx.animation.count;
  if (pixels.height !== size || ![size, width].includes(pixels.width)) throw new Error(ui('help').textContent);
  if (ctx !== view.ctx) return;
  const doc = await connect(ctx, index);
  remember(doc);
  const start = pixels.width === width ? 0 : index * size;
  for (let j = 0; j < size; j++) {
    const row = j * pixels.width * 4;
    doc.pixels.data.set(pixels.data.subarray(row, row + pixels.width * 4), (j * width + start) * 4);
  }
  touched(doc);
}

async function copyNext() {
  const { ctx, index } = view;
  const doc = await connect(ctx, index);
  const next = (index + 1) % ctx.animation.count;
  const stride = ctx.actor.size * 4;
  remember(doc);
  for (let j = 0; j < ctx.actor.size; j++) {
    const row = j * doc.pixels.width * 4;
    doc.pixels.data.copyWithin(row + next * stride, row + index * stride, row + (index + 1) * stride);
  }
  doc.sheet.index = next;
  touched(doc);
}

function frameControls() {
  for (const key of ['pivotX', 'pivotY', 'ground', 'ms', 'event', 'x', 'y']) {
    ui(key).onchange = safe(() => {
      const { track, actor } = view.ctx;
      const input = ui(key);
      if (!input.value && key !== 'event' || !input.checkValidity()) throw new Error('Enter a value in range.');
      if (key === 'event') track.frames[view.index].event = input.value;
      else if (key === 'ms') track.frames[view.index].ms = Number(input.value);
      else if (key === 'x' || key === 'y') {
        if (track.effect) track.effect[key] = Number(input.value);
      } else actor[key] = Number(input.value);
      commit();
    });
    ui(key).onfocus = stop;
  }
  ui('loop').onchange = () => { view.ctx.track.loop = ui('loop').checked; commit(); };
  ui('clear').onclick = safe(() => {
    const frame = view.ctx.track.frames[view.index];
    delete frame.hit;
    delete frame.hurt;
    commit();
  });
}

async function attach() {
  const { ctx, index } = view;
  const placement = { start: index, x: Number(ui('x').value), y: Number(ui('y').value) };
  const effect = await attachment(ui('fx').value, ctx.actor.size, placement);
  if (view.ctx !== ctx) return;
  ctx.track.effect = effect;
  commit();
}

export function editing() {
  frameControls();
  listenEffects();
  ui('edit').onclick = safe(async () => {
    await connect(view.ctx, view.index);
    openPage('editor');
  });
  ui('copy').onclick = safe(copyNext);
  ui('import').onclick = () => ui('file').click();
  ui('file').onchange = safe(importFile);
  ui('silhouette').onchange = () => { view.ctx.part.silhouette = ui('silhouette').checked; commit(); };
  ui('lock').onchange = () => { view.ctx.part.locked = ui('lock').checked; commit(); };
  ui('unlock').onclick = () => { view.ctx.part.locks = []; commit(); };
  ui('palette').onchange = safe(() => {
    const part = view.ctx.part;
    if (!ui('palette').checked) part.allowed = null;
    else {
      ui('palette').checked = false;
      const temp = { pixels: buffer(view.ctx) };
      lockPalette(temp);
      part.allowed = temp.allowed;
      ui('palette').checked = true;
    }
    commit();
  });
  ui('attach').onclick = safe(attach);
  ui('detach').onclick = () => { view.ctx.track.effect = null; commit(); };
  for (const key of ['guide', 'onion', 'ref']) ui(key).onchange = draw;
}
