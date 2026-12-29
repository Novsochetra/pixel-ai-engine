import { byId } from '../dom.js';
import { state } from '../store.js';
import { VIEWS } from './bar-facts.js';
import { runMain, showStep } from './bar.js';
import { showsRoom } from './facts.js';
import { chosenSet, model, tilesChanged } from './model.js';
import { showWhole } from './stage.js';
import { build, circle, letGo, lookCloser, stepBack } from './tools.js';

const inRoom = (act) => () => showsRoom(chosenSet(), model.step) && act();

const STEP_KEYS = Object.fromEntries(VIEWS.map(([name], i) => [i + 1, () => showStep(name)]));
const KEYS = { '+': lookCloser, '=': lookCloser, '-': stepBack, 0: showWhole, h: letGo, c: circle, b: inRoom(build), e: () => byId('tiles-edit').click(), escape: leave, ...STEP_KEYS };

// Esc goes back one thing at a time: the tool first, then the open side.
function leave() {
  if (model.tool === 'move' && !model.draft) {
    tilesChanged({ drawer: '', spot: '' });
  } else {
    letGo();
  }
}

const isBusy = ({ target }) => ['INPUT', 'SELECT', 'TEXTAREA'].includes(target.tagName) || Boolean(document.querySelector('dialog[open], .menu:popover-open'));

export function listenToTileKeys() {
  window.addEventListener('keydown', (event) => {
    if (state.page !== 'tiles' || !chosenSet() || isBusy(event) || event.altKey) {
      return;
    }

    const isCommand = event.metaKey || event.ctrlKey;
    const act = isCommand ? { enter: runMain }[event.key.toLowerCase()] : KEYS[event.key.toLowerCase()];
    if (act) {
      event.preventDefault();
      act();
    }
  });
}
