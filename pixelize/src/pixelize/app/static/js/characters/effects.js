import { layerOf } from '../decode.js';
import { el } from '../dom.js';
import { library, resolveEffect } from '../vfx/library.js';
import { packs } from '../vfx/packs/meta.js';
import { read } from './compose.js';
import { ui, view } from './view.js';

export function effects(filter = '') {
  const all = library().map(({ name }) => ({ id: 'saved/' + name, name, group: 'My VFX', options: { effect: 'saved', name } }));
  for (const pack of packs) {
    for (const item of pack.effects) {
      all.push({ id: pack.id + '/' + item.id, name: item.name, group: pack.name + ' · ' + item.category,
        options: { effect: 'pack', pack: pack.id, ...item } });
    }
  }
  const query = filter.toLowerCase().trim();
  return all.filter(({ id, name, group }) => (name + ' ' + group + ' ' + id).toLowerCase().includes(query));
}

export function fillEffects(selected = ui('fx').value) {
  const list = effects(ui('search').value);
  const groups = new Map();
  for (const item of list) {
    if (!groups.has(item.group)) groups.set(item.group, el('optgroup', { label: item.group }));
    groups.get(item.group).append(new Option(item.name, item.id));
  }
  const empty = list.length ? `Choose effect (${list.length})` : 'No matches';
  ui('fx').replaceChildren(new Option(empty, ''), ...groups.values());
  ui('fx').value = list.some((item) => item.id === selected) ? selected : list.length === 1 ? list[0].id : '';
}

export function listenEffects() {
  ui('search').oninput = () => fillEffects();
  const refresh = () => { if (view.ctx) fillEffects(); };
  window.addEventListener('vfx-saved', refresh);
  window.addEventListener('storage', refresh);
}

export function fitted(width, height, size) {
  const scale = size / Math.max(width, height);
  const w = Math.max(1, Math.round(width * scale));
  const h = Math.max(1, Math.round(height * scale));
  return { w, h, x: Math.floor((size - w) / 2), y: Math.floor((size - h) / 2) };
}

// Keep the independent effect frames so timing can change after attachment.
function fit(pixels, size, count) {
  const width = pixels.width / count;
  if (width === size && pixels.height === size) return pixels;
  const source = layerOf(pixels);
  const sheet = el('canvas', { width: size * count, height: size });
  const brush = sheet.getContext('2d');
  brush.imageSmoothingEnabled = false;
  const { w, h, x, y } = fitted(width, pixels.height, size);
  for (let i = 0; i < count; i++) {
    brush.drawImage(source, i * width, 0, width, pixels.height, i * size + x, y, w, h);
  }
  return read(sheet);
}

export async function attachment(id, size, placement) {
  const item = effects().find((one) => one.id === id);
  if (!item) throw new Error('Choose an effect from My VFX or a pack.');
  const { pixels, recipe } = await resolveEffect(item.options);
  const { start, x, y } = placement;
  const ms = recipe.ms ?? Array(recipe.count).fill(1000 / recipe.fps);
  return { id, name: item.name, start, x, y, ms, loop: recipe.loop, pixels: fit(pixels, size, recipe.count) };
}
