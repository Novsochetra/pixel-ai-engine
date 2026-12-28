import {
  chosenMark,
  choose,
  remove,
  settle,
  showWhole,
  startCircling,
  step,
  stopCircling,
  zoomStep,
} from './acts.js';
import { state } from './state.js';

function settleChosen(to) {
  const mark = chosenMark();
  if (!mark || mark.state !== 'open') {
    return;
  }

  if (to === 'fine' && mark.foundBy === 'user') {
    remove(mark);
  } else {
    settle(mark, to);
  }
}

const KEYS = {
  ArrowDown: () => step(1),
  ArrowUp: () => step(-1),
  f: () => settleChosen('fixed'),
  o: () => settleChosen('fine'),
  c: () => (state.circling ? stopCircling() : startCircling()),
  0: showWhole,
  '+': () => zoomStep(true),
  '=': () => zoomStep(true),
  '-': () => zoomStep(false),
  Escape: () => (state.circling ? stopCircling() : choose(null)),
};

export function listenToKeys() {
  addEventListener('keydown', (event) => {
    const typing = event.target.closest?.('input, select');
    const action = KEYS[event.key];
    if (!action || event.metaKey || event.ctrlKey || event.altKey || (typing && event.key !== 'Escape')) {
      return;
    }

    event.preventDefault();
    action();
  });
}
