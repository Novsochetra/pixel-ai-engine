import { hexOf, pickedColour, rgbOf, sameColour } from '../colour.js';
import { touched } from '../documents.js';
import { byId, el, icon } from '../dom.js';
import { paletteOf, replaceColour, snapToPalette } from '../pixels.js';
import { activeDoc, state, update } from '../store.js';

const replacer = el('input', { type: 'color', class: 'visually-hidden', tabindex: '-1', 'aria-label': 'New colour' });

const pick = (colour, slot = 'colour') => update({ [slot]: pickedColour(colour) });

function pickSecond(event, colour) {
  event.preventDefault();
  pick(colour, 'second');
}

// Every pixel of the chosen colour takes the new one: a blue cape turns red in one step.
replacer.addEventListener('change', () => {
  const doc = activeDoc();
  const to = rgbOf(replacer.value);
  doc.history.record(doc.pixels);
  replaceColour(doc.pixels, state.colour, to);
  pick(to);
  touched(doc);
});

export function replaceColourEverywhere() {
  replacer.value = hexOf(state.colour);
  replacer.click();
}

// The other pictures take this one's colours, each pixel the nearest, so a set looks like one set.
export function sharePalette() {
  const doc = activeDoc();
  const colours = paletteOf(doc.pixels).map(({ colour }) => colour);
  for (const other of state.docs) {
    if (other !== doc && other.pixels) {
      other.history.record(other.pixels);
      snapToPalette(other.pixels, colours);
      touched(other);
    }
  }
}

function swatch({ colour, count }) {
  const hex = hexOf(colour);

  return el('button', {
    class: 'swatch',
    type: 'button',
    style: `background: ${hex}`,
    title: `${hex} · ${count} px (right-click: second colour)`,
    'aria-label': `${hex}, ${count} pixels`,
    'aria-pressed': String(sameColour(colour, state.colour)),
    onClick: () => pick(colour),
    onContextmenu: (event) => pickSecond(event, colour),
  });
}

function tool(name, label, onClick, disabled) {
  return el('button', { class: 'icon-button', type: 'button', 'aria-label': label, title: label, disabled, onClick }, icon(name));
}

export function renderPalettePanel() {
  const doc = activeDoc();
  const panel = byId('palette-panel');
  byId('palette-count').textContent = doc?.palette ? String(doc.palette.length) : '';
  if (!doc?.pixels) {
    panel.replaceChildren(el('p', { class: 'note' }, 'The colours of the picture show here.'));

    return;
  }

  const inPicture = doc.palette.some(({ colour }) => sameColour(colour, state.colour));
  panel.replaceChildren(
    el('div', { class: 'swatches', role: 'group', 'aria-label': 'Colours in this picture' }, ...doc.palette.map(swatch)),
    el('div', { class: 'palette-tools' },
      tool('i-swap', 'Replace the chosen colour everywhere', replaceColourEverywhere, !inPicture),
      tool('i-share', 'Use this palette for all open pictures', sharePalette, state.docs.length < 2)),
    replacer,
  );
}
