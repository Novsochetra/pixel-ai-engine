import { byId } from '../dom.js';
import { state } from '../store.js';
import { canPaste, copyPart, cutPart, flipPart, pastePart, removePart } from './actions.js';
import { shownSelection } from './selection.js';

const BUTTONS = {
  'part-copy': copyPart,
  'part-cut': cutPart,
  'part-paste': pastePart,
  'part-flip-x': () => flipPart('horizontal'),
  'part-flip-y': () => flipPart('vertical'),
  'part-delete': removePart,
};

export function listenToSelectBar() {
  for (const [id, action] of Object.entries(BUTTONS)) {
    byId(id).addEventListener('click', action);
  }
}

export function renderSelectBar() {
  const isChosen = Boolean(shownSelection());
  byId('select-bar').hidden = state.tool !== 'select';
  for (const id of Object.keys(BUTTONS)) {
    byId(id).disabled = id === 'part-paste' ? !canPaste() : !isChosen;
  }
}
