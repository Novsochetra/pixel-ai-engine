import { byId, el } from '../dom.js';
import { chosenSet, model, tilesChanged } from './model.js';
import { pictureAt } from './pictures.js';
import { pictureAddress } from './requests.js';

// What one can pick up and lay on the room: whole blocks as pictures, single blocks by name, then the decor.

const SIZE = 44;
let shown = '';

async function drawPart(canvas, address, box) {
  const image = await pictureAt(address);
  const [left, top, right, bottom] = box ?? [0, 0, image.width, image.height];
  const [width, height] = [right - left, bottom - top];
  const scale = Math.min(SIZE / width, SIZE / height, 2);
  const context = canvas.getContext('2d');
  context.imageSmoothingEnabled = false;
  context.drawImage(image, left, top, width, height, (SIZE - width * scale) / 2, SIZE - height * scale, width * scale, height * scale);
}

function pickButton({ title, address, box, patch }) {
  const canvas = el('canvas', { width: String(SIZE), height: String(SIZE) });
  drawPart(canvas, address, box).catch(() => {});

  return el('button', { class: 'tile-pick', type: 'button', title, 'aria-label': title, 'data-pick': `${patch.tool} ${patch.piece}`,
    onClick: () => tilesChanged({ ...patch, draft: null }) }, canvas);
}

function blockPicks(set) {
  const blocks = [['block', 'block', 'Whole block, 3 by 3'], ['bareblock', 'bare-block', 'Whole block without its cover']];

  return blocks.filter(([name]) => name === 'block' || set.made.includes('cover'))
    .map(([name, tool, title]) => pickButton({ title, address: pictureAddress(set, name), patch: { tool, piece: 0 } }));
}

const SINGLES = [
  ['ground', 'Ground', 'One block of ground'],
  ['bare', 'Bare ground', 'One block of ground without its cover'],
  ['hole', 'Wall behind', 'A darker wall behind, as in a hole or a room'],
  ['water', 'Water', 'One block of water'],
  ['air', 'Erase', 'Take a block or a decor piece away'],
];

function singlePicks(set) {
  const pick = ([tool, title, hint]) => el('button', { class: 'text-button', type: 'button', title: hint, 'data-pick': `${tool} 0`,
    onClick: () => tilesChanged({ tool, piece: 0, draft: null }) }, title);

  return SINGLES.filter(([tool]) => tool !== 'bare' || set.made.includes('cover')).map(pick);
}

function decorPicks(set) {
  if (!set.decor.length) {
    return [];
  }

  const address = pictureAddress(set, 'decor');

  return set.decor.map((box, i) => pickButton({ title: `Decor ${i + 1}`, address, box, patch: { tool: 'decor', piece: i + 1 } }));
}

export function renderPalette(isOpen) {
  const set = chosenSet();
  const bar = byId('tiles-palette');
  const hasBlocks = Boolean(set?.made.length);
  bar.hidden = !isOpen || !hasBlocks;
  if (bar.hidden) {
    return;
  }

  const signature = `${set.number} ${set.drawn} ${set.placed.length} ${set.decor.length}`;
  if (shown !== signature) {
    shown = signature;
    bar.replaceChildren(...blockPicks(set), ...singlePicks(set), ...decorPicks(set));
  }

  bar.querySelectorAll('[data-pick]').forEach((button) => button.setAttribute('aria-pressed', String(button.dataset.pick === `${model.tool} ${model.piece}`)));
}
