import { isOwnSet } from '../colour-sets.js';
import { byId, el } from '../dom.js';
import { AS_IT_IS } from '../documents.js';
import { activeDoc, state, update } from '../store.js';

const FREE = [0, 4, 8, 16, 32];
const COLOUR_STEPS = [2, 4, 8, 12, 16, 24, 32, 48, 64, 96, 128, 192, 256];

const change = (next) => update({ settings: { ...state.settings, ...next } });

function row(label, control) {
  return el('label', { class: 'row' }, el('span', { class: 'row__label' }, label), control);
}

function select(value, choices, onPick, label) {
  const picker = el(
    'select',
    { 'aria-label': label, onChange: (event) => onPick(event.target.value) },
    ...choices.map(([option, text]) => el('option', { value: option }, text)),
  );
  picker.value = value;

  return picker;
}

function backgroundRow() {
  const choice = (value, text) =>
    el('button', { type: 'button', 'aria-pressed': String(state.settings.background === value), onClick: () => change({ background: value }) }, text);

  return el('div', { class: 'row' },
    el('span', { class: 'row__label' }, 'Background'),
    el('div', { class: 'segmented', role: 'group', 'aria-label': 'Background' }, choice('keep', 'Keep'), choice('clear', 'Clear')));
}

function noteText() {
  const doc = activeDoc();
  if (doc?.ofSet) {
    return 'Part of a tile set: what you draw goes into every tile and into the test room.';
  }

  if (!doc?.info) {
    return 'Settings apply when a picture is opened, and to Pixelize again.';
  }

  if (doc.info.isAsItWas) {
    return 'Kept as it is: no pixel or colour was changed.';
  }

  return doc.info.pixel === null
    ? 'No pixels of its own: cut to the width.'
    : `On its own pixels, about ${doc.info.pixel.toFixed(1)} px each.`;
}

export function renderPixelizePanel(actions) {
  const { options, settings, busy, docs } = state;
  if (!options) {
    return;
  }

  const palettes = options.palettes.map((palette) => [palette.value, palette.label]);
  const steps = COLOUR_STEPS.filter((count) => count >= options.colours.min && count <= options.colours.max);
  const widths = [['auto', 'Its own pixels'], [AS_IT_IS, 'As it is (finished art)'], ...options.widths.map((width) => [String(width), `${width} px wide`])];
  byId('pixelize-panel').replaceChildren(
    row('Palette', select(settings.palette, palettes, (palette) => change({ palette }), 'Palette')),
    isOwnSet(options, settings.palette) ? row('Extra colours', select(String(settings.free), FREE.map((count) => [String(count), String(count)]), (free) => change({ free: Number(free) }), 'Colours a picture may add that the set has nothing like')) : row('Max colours', select(String(settings.colours), steps.map((count) => [String(count), String(count)]), (colours) => change({ colours: Number(colours) }), 'Max colours')),
    row('Width', select(settings.width, widths, (width) => change({ width }), 'Width')),
    backgroundRow(),
    el('div', { class: 'actions' },
      el('button', { class: 'primary-button', type: 'button', disabled: !activeDoc() || Boolean(activeDoc().ofSet) || Boolean(busy), title: 'Pixelize this picture again (⌘↩)', onClick: actions.pixelize }, 'Pixelize'),
      el('button', { class: 'secondary-button', type: 'button', disabled: docs.length < 2 || Boolean(busy), title: 'Pixelize every open picture with these settings', onClick: actions.pixelizeAll }, 'All pictures')),
    el('p', { class: 'note', 'aria-live': 'polite' }, noteText()),
  );
}
