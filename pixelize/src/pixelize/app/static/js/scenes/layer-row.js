import { el, icon } from '../dom.js';
import { tip } from '../tips.js';
import { rename, toggle } from './acts.js';
import { goToBox } from './camera.js';
import { boxOf, isPainting, pictureOf } from './facts.js';
import { model, scenesChanged, select } from './model.js';
import { pictureAddress } from './requests.js';
import { hasOwnWay } from './scroll.js';

// One row of the list: a layer, or a group with its layers under it.

const SWITCHES = [
  { field: 'is_locked', icons: ['i-unlock', 'i-lock'], names: ['Lock', 'Unlock'], words: 'A locked layer cannot be moved, and a press goes through it.' },
  { field: 'is_hidden', icons: ['i-eye', 'i-eye-off'], names: ['Hide', 'Show'], words: 'A hidden layer never goes to the game.' },
];

function switchOf(row, { field, icons, names, words }) {
  const at = Number(row[field]);
  const button = el('button', { class: 'icon-button layer__switch', type: 'button', 'data-on': String(row[field]), onClick: () => toggle(row, field) }, icon(icons[at]));
  tip(button, { name: `${names[at]} ${row.name}`, words });

  return button;
}

function startRename(name, row) {
  const input = el('input', { class: 'layer__rename', type: 'text', value: row.name, maxlength: '80', 'aria-label': 'Name' });
  let isOver = false;
  const end = (isKept) => {
    if (!isOver) {
      isOver = true;
      input.replaceWith(name);
      if (isKept) {
        rename(row.id, input.value);
      }

      scenesChanged();
    }
  };
  input.addEventListener('blur', () => end(true));
  input.addEventListener('keydown', ({ key }) => ['Enter', 'Escape'].includes(key) && end(key === 'Enter'));
  name.replaceWith(input);
  input.select();
}

function press(event, row) {
  const isMore = event.shiftKey || event.metaKey || event.ctrlKey;
  const next = new Set(isMore ? model.selected : []);
  next[isMore && next.has(row.id) ? 'delete' : 'add'](row.id);
  select(next);
}

function nameOf(row) {
  const name = el('button', { class: 'layer__name', type: 'button', title: row.name, onClick: (event) => press(event, row) }, row.name);
  name.addEventListener('dblclick', () => startRename(name, row));
  name.addEventListener('keydown', (event) => event.key === 'F2' && startRename(name, row));
  name.setAttribute('aria-description', 'Double press or F2 to name it');

  return name;
}

function foldOf(row) {
  const isFolded = model.folded.has(row.id);
  const button = el('button', { class: 'icon-button layer__fold', type: 'button', 'aria-expanded': String(!isFolded), 'aria-label': isFolded ? 'Open the group' : 'Fold the group', onClick: () => {
    const folded = new Set(model.folded);
    folded[isFolded ? 'delete' : 'add'](row.id);
    scenesChanged({ folded });
  } }, isFolded ? '▸' : '▾');

  return button;
}

function thumbOf(layer) {
  const picture = pictureOf(model.scene, layer);
  const button = el('button', { class: 'layer__thumb', type: 'button', onClick: () => {
    select([layer.id]);
    goToBox(boxOf(model.scene, layer));
  } }, el('img', { fetchpriority: 'high', src: pictureAddress(model.scene, picture), alt: '', loading: 'lazy', decoding: 'async', draggable: false }));
  tip(button, { name: `Go to ${layer.name}`, words: `${picture.width} × ${picture.height} pixels` });

  return button;
}

function badgesOf(layer) {
  const badges = [];
  if (layer.is_guide) {
    badges.push(el('span', { class: 'layer__badge', title: 'Only to check sizes. It never goes to the game' }, 'guide'));
  }

  if (hasOwnWay(layer)) {
    badges.push(el('span', { class: 'layer__badge', title: 'Its speed in the scroll view. ↔ goes on sideways' }, `${layer.speed}×${layer.is_repeated ? ' ↔' : ''}`));
  }

  if (isPainting(pictureOf(model.scene, layer))) {
    badges.push(el('span', { class: 'layer__badge layer__badge--bad', title: 'More than 256 colours: this is a painting, not pixel art yet' }, 'painting'));
  }

  return badges;
}

export function rowOf({ kind, row }) {
  const isGroup = kind === 'group';
  const inside = isGroup ? [foldOf(row), icon('i-folder'), nameOf(row)] : [thumbOf(row), nameOf(row), ...badgesOf(row)];

  return el('li', { class: `layer layer--${kind}`, 'data-id': String(row.id), 'data-inside': String(Boolean(row.group)), 'data-hidden': String(row.is_hidden), draggable: true },
    ...inside, ...SWITCHES.map((each) => switchOf(row, each)));
}
