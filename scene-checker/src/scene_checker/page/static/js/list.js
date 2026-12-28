import { byId, el } from '/shared/js/dom.js';
import { countWords, factsOf, shownMarks } from './marks.js';
import { state } from './state.js';

const button = (text, title, onClick) => el('button', { type: 'button', class: 'button', title, onClick }, text);

function buttonsFor(mark, actions) {
  if (mark.state !== 'open') {
    return [button('Open it again', '', () => actions.settle(mark, 'open'))];
  }

  const second =
    mark.foundBy === 'user'
      ? button('Remove', 'Key O', () => actions.remove(mark))
      : button('It is fine', 'Key O', () => actions.settle(mark, 'fine'));

  return [button('Fixed', 'Key F', () => actions.settle(mark, 'fixed')), second];
}

function row(mark, number, actions) {
  const chosen = mark.id === state.chosen;
  const go = el(
    'button',
    { type: 'button', class: 'row__go', 'aria-current': String(chosen), onClick: () => actions.choose(mark) },
    el('span', { class: 'row__number' }, String(number)),
    el('span', { class: 'row__words' }, mark.words),
    el('span', { class: 'row__facts' }, factsOf(mark)),
  );
  const item = el('li', { class: 'row' }, go);
  item.dataset.chosen = String(chosen);
  if (chosen) {
    item.append(el('div', { class: 'row__buttons' }, ...buttonsFor(mark, actions)));
  }

  return item;
}

function emptyWords() {
  if (state.shown === 'done') {
    return 'Nothing is done yet.';
  }

  const never = !state.data.report.checked.length;

  return never ? 'This scan is not checked yet. Run: scene-checker check' : 'No open spots here. Circle one if you see it.';
}

export function showList(actions) {
  const marks = shownMarks(state.data.report.marks, state.zone, state.shown);
  const rows = marks.map((mark, at) => row(mark, at + 1, actions));
  byId('count').textContent = countWords(marks.length, state.shown);
  byId('list').replaceChildren(...(rows.length ? rows : [el('li', { class: 'list__empty' }, emptyWords())]));
  byId('list').querySelector('[data-chosen="true"]')?.scrollIntoView({ block: 'nearest' });

  for (const choice of byId('shown').children) {
    choice.setAttribute('aria-pressed', String(choice.dataset.shown === state.shown));
  }
}

export function showUnchecked() {
  const missing = state.data.report.notChecked;
  const lines = missing.map(({ name, why }) => el('p', {}, el('b', {}, name), `: ${why}`));
  byId('unchecked').hidden = !missing.length;
  byId('unchecked').replaceChildren(el('summary', {}, `Not checked (${missing.length})`), ...lines);
}
