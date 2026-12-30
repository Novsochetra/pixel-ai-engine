import { bufferFromUrl, layerOf } from '../decode.js';
import { byId, el } from '../dom.js';
import { openPage } from '../pages.js';
import { pause } from '../player/playback.js';
import { activeDoc, onChange, state } from '../store.js';
import { createEffect } from '../studio/actions.js';
import { controls } from './controls.js';
import { design, generate, presets } from './design.js';
import { library, save, snapshot } from './library.js';
import { renderPack } from './packs/engine.js';
import { startPacks } from './packs/picker.js';
import { cell, play, preview } from './preview.js';

let recipe;
let source;
let visible = false;
let initialized = false;
let savedName;
let ticket = 0;
const message = (text) => { byId('fx-message').textContent = text; };
const safe = (action) => async () => {
  try {
    await action();
  } catch (error) {
    message(error.message);
  }
};

async function choose(item, pixels, tile) {
  const mine = ++ticket;
  const next = item.effect === 'pack' || item.effect === 'sheet' ? { ...item } : design(item);
  let rendered = pixels;
  try {
    if (item.effect === 'pack' && !rendered) rendered = await renderPack(next);
  } catch (error) {
    message(error.message);
    return;
  }
  if (mine !== ticket) return;
  recipe = next;
  source = rendered;
  savedName = tile?.parentElement === byId('fx-library') ? item.name : null;
  message('');
  for (const button of document.querySelectorAll('.fx-tile')) {
    button.setAttribute('aria-pressed', String(button === tile));
  }
  byId('fx-title').textContent = byId('fx-name').value = item.name;
  controls(recipe, () => preview(recipe, source ?? generate(recipe)));
  preview(recipe, source ?? generate(recipe));
}

function tile(item) {
  let pixels;
  const button = el('button', { class: 'fx-tile', onClick: () => choose(item, pixels, button) }, item.name);
  function thumbnail(buffer, width) {
    const frame = width ?? buffer.height;
    const index = Math.floor(buffer.width / frame / 3);
    button.prepend(cell(layerOf(buffer), index, frame));
    button.disabled = false;
  }
  if (item.effect === 'sheet') {
    button.disabled = true;
    bufferFromUrl(item.png).then((buffer) => {
      pixels = buffer;
      thumbnail(buffer);
    }).catch(() => message('A saved preview could not load.'));
  } else if (item.effect === 'pack') {
    button.disabled = true;
    renderPack(item, true).then((buffer) => thumbnail(buffer, buffer.width)).catch((error) => message(error.message));
  } else {
    thumbnail(generate(design(item)));
  }
  return button;
}

function refresh() {
  const items = library();
  byId('fx-library').replaceChildren(...(items.length ? items.map(tile) : [el('p', {}, 'Saved designs appear here in this browser.')]));
}

function duplicate() {
  const name = (byId('fx-name').value.trim() || 'Effect').slice(0, 50);
  const names = new Set(library().map((item) => item.name));
  let copy = name + ' copy';
  for (let i = 2; names.has(copy); i++) copy = name + ' copy ' + i;
  save(copy, recipe);
  choose({ ...recipe, name: copy }, source);
  savedName = copy;
  message(`Saved ${copy}`);
}

async function open() {
  const button = byId('fx-open');
  button.disabled = true;
  try {
    await createEffect({ ...recipe, name: byId('fx-name').value.trim() }, source);
    openPage('editor');
  } finally {
    button.disabled = false;
  }
}

function enter() {
  if (state.page === 'vfx') byId('fx-capture').disabled = !activeDoc()?.sheet;
  if (visible === (state.page === 'vfx')) return;
  visible = !visible;
  if (!visible) {
    play(false);
    return;
  }
  pause();
  if (!initialized) {
    const tiles = presets.map(tile);
    byId('fx-presets').replaceChildren(...tiles);
    choose(presets[1], null, tiles[1]);
    initialized = true;
  } else {
    play(recipe.effect !== 'blank');
  }
  refresh();
}

export function startVfx() {
  byId('fx-new').onclick = () => choose({ name: 'New particles', effect: 'particles' });
  byId('fx-blank').onclick = () => choose({ name: 'New animation', effect: 'blank' });
  byId('fx-name').oninput = (e) => { byId('fx-title').textContent = e.target.value; };
  byId('fx-bg').onchange = (e) => { byId('fx-stage').dataset.bg = e.target.value; };
  byId('fx-open').onclick = safe(open);
  byId('fx-save').onclick = safe(() => {
    const name = byId('fx-name').value.trim();
    const replacing = name === savedName;
    if (replacing && !confirm(`Replace “${name}” in My VFX?`)) return;
    savedName = save(name, recipe, replacing);
    message(`Saved ${savedName}`);
  });
  byId('fx-copy').onclick = safe(duplicate);
  byId('fx-capture').onclick = safe(() => {
    const doc = activeDoc();
    const item = snapshot(doc);
    const name = prompt('Save editor frames to My VFX as', doc.name.slice(0, 60));
    if (name) message(`Saved ${save(name, item)}`);
  });
  window.addEventListener('vfx-saved', refresh);
  window.addEventListener('storage', () => { if (visible) refresh(); });
  onChange(enter);
  startPacks(choose);
}
