import { el } from '/js/dom.js';
import { activeDoc } from '/js/store.js';
import { fix, stopFix } from './fix.js';
import { centsOf, doneCount, workText } from './progress.js';

const PRICE = 'Claude draws on the picture, and you see each change. It fixes up to 4 places at once. One small place costs about 5 cents, a long list 50 or more. It stops by itself at about 100.';

export function fixLabel({ found, chosen }) {
  if (found.places.length === 1) {
    return 'Fix it';
  }

  return chosen === null ? `Fix all ${found.places.length}` : `Fix place ${chosen + 1}`;
}

const button = (kind, text, onClick) =>
  el('div', { class: 'actions' }, el('button', { class: `${kind}-button`, type: 'button', onClick }, text));

const note = (text) => el('p', { class: 'note' }, text);

export function fixPart(record) {
  const { found, fixing, fixed } = record;
  if (fixing) {
    return [
      el('p', { class: 'review-now' }, el('span', {}, `Claude ${workText(fixing)}`), el('span', { class: 'review-now__done' }, `${doneCount(record)} of ${fixing.numbers.length} done`)),
      note(`A hard place can take a minute or two. Used about ${centsOf(fixing)} cents so far.`),
      button('secondary', 'Stop', () => stopFix(activeDoc())),
    ];
  }

  if (!found?.places.length) {
    return [];
  }

  const done = fixed && [note(fixed.said), note(`Used about ${fixed.cents} cents. Undo takes the whole fix back. Review again to check it.`)];

  return [...(done ?? [note(PRICE)]), button('primary', fixLabel(record), () => fix(activeDoc()))];
}
