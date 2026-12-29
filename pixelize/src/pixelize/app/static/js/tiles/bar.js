import { byId, el } from '../dom.js';
import { isShown, mainAct, shortTitle, VIEWS, wrongIn } from './bar-facts.js';
import { isStepDone, stateOf } from './facts.js';
import { menuUnder } from './menu.js';
import { chosenSet, model, tilesChanged } from './model.js';
import { moreEntries } from './more.js';
import { openNewSet } from './new-set.js';
import { askTiles, exportFiles } from './requests.js';

// The one bar of the Tiles page: which set, which step, what to do, and the next step as the main button.

function chooseSet(number) {
  history.replaceState(null, '', `#tiles/${number}`);
  tilesChanged({ chosen: number, step: null, view: null, spot: '', draft: null, painted: [], target: null });
}

function setEntries() {
  const sets = [...model.sets].reverse().map((set) => ({
    title: set.name,
    note: `${set.number}. ${set.state === 'stuck' ? 'Stuck' : stateOf(set)[1]}`,
    isOn: set === chosenSet(),
    run: () => chooseSet(set.number),
  }));

  return [{ title: 'New tile set…', run: openNewSet }, null, ...sets];
}

export const showStep = (name) => isStepDone(chosenSet(), name) && tilesChanged({ step: name, draft: null, spot: '' });

const steps = new Map(VIEWS.map(([name, title], i) => {
  const count = el('span', { class: 'tile-step__count' });
  const button = el('button', { type: 'button', title: `${title} (${i + 1})`, onClick: () => showStep(name) }, `${i + 1} ${shortTitle([name, title])}`, count);

  return [name, { button, count, title }];
}));

function renderSteps(set) {
  for (const [name, { button, count, title }] of steps) {
    const wrong = wrongIn(set, name);
    button.disabled = !isStepDone(set, name);
    button.setAttribute('aria-pressed', String(isShown(set, model.step, name)));
    button.setAttribute('aria-label', wrong ? `${title}, ${wrong} to check` : title);
    count.textContent = wrong || '';
  }
}

const ACTS = {
  about: () => tilesChanged({ drawer: 'about' }),
  next: (_, { step }) => showStep(step),
  export: (set) => exportFiles(set),
  yes: (set) => askTiles('yes', { set: set.number, yes: true, drawn: set.drawn }),
};

export function runMain() {
  const set = chosenSet();
  const main = mainAct(set, model.step);

  return ACTS[main.act]?.(set, main);
}

export function renderBar() {
  const set = chosenSet();
  byId('tiles-set').textContent = set.name;
  renderSteps(set);
  byId('tiles-check').setAttribute('aria-pressed', String(model.drawer === 'check'));

  const { act, title, hint } = mainAct(set, model.step);
  Object.assign(byId('tiles-main'), { textContent: title, title: act ? `${hint} (⌘↩)` : hint, disabled: !act });
}

export function listenToBar() {
  menuUnder(byId('tiles-set'), 'Tile sets', setEntries);
  byId('tiles-steps').append(...[...steps.values()].map(({ button }) => button));
  menuUnder(byId('tiles-more'), 'More', moreEntries);
  byId('tiles-check').addEventListener('click', () => tilesChanged({ drawer: model.drawer === 'check' ? '' : 'check' }));
  byId('tiles-main').addEventListener('click', runMain);
}
