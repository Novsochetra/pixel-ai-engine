import { answer } from '../api.js';
import { refreshSets } from '../colour-sets.js';
import { byId, el } from '../dom.js';
import { showToast } from '../toast.js';
import { tilesChanged } from './model.js';
import { askTiles } from './requests.js';
import { coloursRow, kindRow, paintingRow, paintingsIn, row, setRows, settingsIn, tileRow } from './settings-form.js';

const isEnough = ({ pattern, wall, edges }) => Boolean(pattern || (wall && edges));

// The words are there before the press, as some browsers let a page copy only at once.
async function wordsPart() {
  const { pattern, decor } = await fetch('/api/tiles/words').then(answer);
  const copy = (title, words) => el('button', { class: 'text-button', type: 'button', onClick: async () => {
    await navigator.clipboard.writeText(words);
    showToast('Copied. Paste it into ChatGPT or Krea, and say what the ground is made of.');
  } }, title);

  return el('div', { class: 'actions' }, copy('Copy words for a block', pattern), copy('Copy words for decor', decor));
}

async function make(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const { name, ...settings } = settingsIn(form);
  const paintings = await paintingsIn(form);
  if (!isEnough(paintings)) {
    showToast('Give a painting of a whole block, or a wall and its edges.', 'error');

    return;
  }

  byId('tiles-new-dialog').close();
  // The newest set shows by itself, so the page goes along with this one from its first step.
  tilesChanged({ chosen: null, step: null, view: null });
  await askTiles('new', { name, settings, paintings });
}

function formParts(close) {
  return [
    el('h2', { class: 'tile-head__name' }, 'New tile set'),
    row('Name', el('input', { type: 'text', name: 'name', required: true, maxlength: '80', placeholder: 'Stair' })),
    paintingRow('pattern', 'Whole block'),
    el('p', { class: 'note' }, 'One picture on flat magenta: a block with a rim on all four sides, the same rim round a window, and a strip of grass. This gives the best joins.'),
    el('div', { 'data-words': '' }),
    paintingRow('decor', 'Decor, if any'),
    el('details', {}, el('summary', {}, 'Or a wall and its edges'), paintingRow('wall', 'Wall'), paintingRow('edges', 'Edges'), paintingRow('cover', 'Grass or cover'),
      el('p', { class: 'note' }, 'Edges: a long top, a long underside, a left end and a right end on flat magenta.')),
    kindRow('earth'), tileRow(16), coloursRow(48), ...setRows({ palette: 'none', free: 0 }),
    el('div', { class: 'actions' }, el('button', { class: 'secondary-button', type: 'button', onClick: close }, 'Cancel'), el('button', { class: 'primary-button', type: 'submit' }, 'Make tiles')),
  ];
}

export async function openNewSet() {
  await refreshSets().catch(() => {});
  const dialog = byId('tiles-new-dialog');
  dialog.replaceChildren(el('form', { class: 'tile-form', onSubmit: make }, ...formParts(() => dialog.close())));
  dialog.showModal();
  wordsPart().then((part) => dialog.querySelector('[data-words]')?.replaceWith(part), () => {});
}
