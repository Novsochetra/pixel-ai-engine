import { AS_IT_IS, openPicture } from './documents.js';
import { field, openForm, pair } from './dialog.js';
import { el } from './dom.js';
import { state } from './store.js';

// An empty picture to draw on from the first pixel, for the user and for Claude.

export const LARGEST_BLANK = 1024;
const QUICK_SIZES = [16, 32, 64, 128, 256];
const FIRST_SIZE = 64;

function checkSize(...sides) {
  if (!sides.every((side) => Number.isInteger(side) && side >= 1 && side <= LARGEST_BLANK)) {
    throw new Error(`Each side is a whole number from 1 to ${LARGEST_BLANK}.`);
  }
}

// It goes the way of any file, so it is kept and brought back like the others.
export async function openBlank({ name, width, height }) {
  checkSize(width, height);
  const canvas = el('canvas', { width, height });
  const blob = await new Promise((resolve) => canvas.toBlob(resolve));
  const doc = await openPicture(new File([blob], `${name || 'New picture'}.png`, { type: 'image/png' }), { ...state.settings, width: AS_IT_IS });
  doc.isUsed = true;

  return doc;
}

const sideField = (title, name) =>
  field(title, { name, type: 'number', min: '1', max: String(LARGEST_BLANK), step: '1', required: true, inputmode: 'numeric', value: String(FIRST_SIZE) });

function quickSize(side) {
  const choose = ({ currentTarget }) => {
    const { width, height } = currentTarget.form.elements;
    width.value = side;
    height.value = side;
  };

  return el('button', { type: 'button', title: `${side} × ${side} pixels`, onClick: choose }, String(side));
}

export function askForBlank(onError) {
  openForm({
    title: 'New picture',
    words: 'An empty picture, to draw on from the first pixel.',
    fields: [
      field('Name', { name: 'name', type: 'text', maxlength: '80', placeholder: 'New picture' }),
      el('div', { class: 'segmented blank-sizes', role: 'group', 'aria-label': 'Quick sizes' }, ...QUICK_SIZES.map(quickSize)),
      pair(sideField('Width in pixels', 'width'), sideField('Height in pixels', 'height')),
    ],
    go: 'Make it',
    onGo: (given) => openBlank({ name: given.get('name').trim(), width: Number(given.get('width')), height: Number(given.get('height')) }).catch((error) => onError(error.message)),
  });
}
