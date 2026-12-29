import { byId, el } from '../dom.js';
import { box } from '../stage.js';
import { activeDoc, onChange, update } from '../store.js';
import { showToast } from '../toast.js';
import { byHandWords, canPolish, hasUnsent, picturesToPolish, titleOf } from './linked.js';
import { chosenSet, model, onTilesChange, tilesChanged } from './model.js';
import { openTile } from './polish.js';
import { atMiddle } from './stage.js';

// In the editor, under a tile picture: which one it is, whether it is on the tiles yet, and the way back.

const parts = {};

const setShown = () => model.sets.find(({ number }) => number === activeDoc()?.ofSet?.set);

const open = (set, picture) => openTile(set, picture).catch((error) => showToast(error.message, 'error'));

// The Tiles page shows the room, or the step this picture is part of.
function goToTiles() {
  const { set, picture } = activeDoc().ofSet;
  const step = { room: 'room', pixels: 'pixels' }[picture] ?? 'tiles';
  tilesChanged({ chosen: set, step, view: null, spot: '', drawer: '' });
  location.hash = `#tiles/${set}`;
}

function build() {
  parts.choice = el('select', { 'aria-label': 'Picture of this tile set', title: 'Choose what to draw on', onChange: ({ target }) => open(setShown(), target.value) });
  parts.text = el('span', { class: 'polish-bar__text', role: 'status' });
  parts.back = el('button', { class: 'secondary-button', type: 'button', title: 'Back to the Tiles page', onClick: goToTiles }, 'Tiles');
  parts.bar = el('div', { class: 'polish-bar', role: 'group', 'aria-label': 'Tile set', hidden: true }, parts.choice, parts.text, parts.back);
  byId('stage').append(parts.bar);
}

function textOf(doc, set) {
  if (hasUnsent(doc)) {
    return 'Saving…';
  }

  if (set.state === 'making') {
    return 'The tiles are being made…';
  }

  return byHandWords(set) || 'What you draw goes into every tile';
}

let listed = '';

function render() {
  const [doc, set] = [activeDoc(), setShown()];
  parts.bar.hidden = !set;
  if (!set) {
    return;
  }

  const pictures = picturesToPolish(set);
  const signature = JSON.stringify([set.number, set.name, pictures]);
  if (listed !== signature) {
    listed = signature;
    parts.choice.replaceChildren(...pictures.map((name) => new Option(`${set.name}: ${titleOf(set, name)}`, name)));
  }

  parts.choice.value = doc.ofSet.picture;
  parts.text.textContent = textOf(doc, set);
}

// The picture in the middle of the Tiles page, at the same spot and as near.
export async function editPixels() {
  const middle = atMiddle();
  if (!middle || !canPolish(middle.name)) {
    return;
  }

  const doc = await open(chosenSet(), middle.name);
  if (doc) {
    const { width, height } = box();
    const { zoom } = model.view;
    doc.view = { zoom, x: Math.round(width / 2 - middle.x * zoom), y: Math.round(height / 2 - middle.y * zoom) };
    location.hash = '';
    update({ tool: 'pencil', mode: 'pixel' });
  }
}

export function startPolishBar() {
  build();
  onChange(render);
  onTilesChange(render);
}
