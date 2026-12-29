import { ownSets } from '../colour-sets.js';
import { el } from '../dom.js';
import { state } from '../store.js';
import { KINDS } from './facts.js';
import { askTiles, paintingFrom } from './requests.js';

const PIECES = [
  ['pattern', 'Whole block'],
  ['cover', 'Grass or cover'],
  ['decor', 'Decor'],
  ['wall', 'Wall'],
  ['edges', 'Edges'],
  ['top', 'Only the top'],
  ['underside', 'Only the underside'],
  ['left', 'Only the left end'],
  ['right', 'Only the right end'],
];

export const row = (label, field) => el('label', { class: 'row' }, el('span', { class: 'row__label' }, label), field);

export function choice(name, options, value) {
  return el('select', { name }, ...options.map(([key, title]) => el('option', { value: String(key), selected: key === value }, title)));
}

export const count = (name, value, { min, max, step = 1 }) => el('input', { type: 'number', name, value: String(value), min: String(min), max: String(max), step: String(step) });

const picker = (name) => el('input', { type: 'file', name, accept: 'image/png,image/jpeg,image/webp' });

export const kindRow = (value) => row('Material', choice('kind', KINDS, value));
export const tileRow = (value) => row('Tile', choice('tile', [[16, '16 px, as the game'], [32, '32 px']], value));
export const coloursRow = (value) => row('Colours', count('colours', value, { min: 2, max: 256 }));
// Nothing to choose until there is a set.
export function setRows({ palette, free }) {
  const names = [...new Set([...ownSets(state.options).map(({ value }) => value), ...(palette === 'none' ? [] : [palette])])];
  if (!names.length) {
    return [];
  }

  return [row('Colour set', choice('palette', [['none', 'None'], ...names.map((name) => [name, name])], palette)), row('Extra colours', count('free', free, { min: 0, max: 32 }))];
}

export const paintingRow = (name, title) => row(title, picker(name));

const PERCENTS = ['wall_grey', 'wall_light', 'middle_dark', 'edge_grey', 'edge_light'];
const LIMITS = { grey: { min: 0, max: 100 }, light: { min: 20, max: 200 }, dark: { min: 0, max: 100 } };
const percentRow = (settings, name, title) => row(title, count(name, Math.round(settings[name] * 100), LIMITS[name.split('_')[1]]));

export function settingsIn(form) {
  const given = Object.fromEntries([...new FormData(form)].filter(([, value]) => typeof value === 'string'));

  return Object.fromEntries(Object.entries(given).map(([name, value]) => {
    if (['kind', 'name', 'palette'].includes(name)) {
      return [name, value];
    }

    return [name, PERCENTS.includes(name) ? Number(value) / 100 : Number(value)];
  }));
}

export async function paintingsIn(form) {
  const files = [...new FormData(form)].filter(([, value]) => value instanceof File && value.size);

  return Object.fromEntries(await Promise.all(files.map(async ([name, file]) => [name, await paintingFrom(file)])));
}

async function makeAgain(event, set) {
  event.preventDefault();
  const form = event.currentTarget;
  await askTiles('change', { set: set.number, settings: settingsIn(form), paintings: await paintingsIn(form) });
}

export function settingsForm(set) {
  const { settings } = set;

  return el('section', { class: 'tile-part' },
    el('form', { class: 'tile-form', onSubmit: (event) => makeAgain(event, set) },
      kindRow(settings.kind), tileRow(settings.tile), coloursRow(settings.colours), ...setRows(settings),
      row('Wall starts at', count('wall_from', settings.wall_from, { min: 0, max: 2048 })),
      percentRow(settings, 'wall_grey', 'Wall grey %'), percentRow(settings, 'wall_light', 'Wall light %'),
      percentRow(settings, 'middle_dark', 'Dark middle %'),
      percentRow(settings, 'edge_grey', 'Edges grey %'), percentRow(settings, 'edge_light', 'Edges light %'),
      el('p', { class: 'note' }, 'Leave a painting empty to keep the one there is.'),
      ...PIECES.map(([name, title]) => paintingRow(name, title)),
      el('button', { class: 'primary-button', type: 'submit', disabled: set.state === 'making' }, 'Make again')));
}
