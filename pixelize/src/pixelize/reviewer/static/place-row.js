import { layerOf } from '/js/decode.js';
import { el } from '/js/dom.js';
import { overlapOf, partOf, rectOf, wholeOf } from '/js/select/part.js';
import { beforeOf, changesBetween } from '/js/work/before.js';
import { wordsOf } from './asked.js';
import { clock } from './clock.js';
import { handAt, stateOf } from './progress.js';

// A fix often goes a little past its mark, and a place is read better with what is around it.
const AROUND = 4;

export function aroundPlace({ area }, picture) {
  const { x, y, width, height } = rectOf(area);

  return overlapOf({ x: x - AROUND, y: y - AROUND, width: width + AROUND * 2, height: height + AROUND * 2 }, wholeOf(picture));
}

function picture(name, pixels) {
  const layer = layerOf(pixels);
  layer.className = 'review-pair__art';

  return el('span', { class: 'review-pair__side' }, el('span', { class: 'review-pair__name' }, name), layer);
}

const pairOf = (before, after, area) =>
  el('span', { class: 'review-pair' }, picture('Before', partOf(before, area)), picture('After', partOf(after, area)));

// The clock starts again with each step, so a long thought does not look like a stopped fix.
const stateLine = (state, hand) => el('span', { class: 'review-place__state' }, el('span', {}, state), hand ? clock(hand.since) : null);

const sayLine = (say) => el('span', { class: 'review-place__say' }, `“${say}”`);

export function placeRow(doc, record, { index, onChoose }) {
  const place = record.found.places[index];
  const before = beforeOf(doc)?.pixels;
  const area = aroundPlace(place, doc.pixels);
  const isChanged = Boolean(before) && changesBetween(before, doc.pixels, area).count > 0;
  const state = stateOf(record, index + 1, isChanged);
  const hand = handAt(record.fixing, index + 1);
  const say = hand ? hand.say : record.says[index + 1];

  return el('li', {},
    el('button', { class: 'review-place', type: 'button', 'aria-pressed': String(index === record.chosen), 'data-working': String(Boolean(hand)), title: 'Show this place', onClick: () => onChoose(index) },
      el('span', { class: 'review-place__number' }, String(index + 1)),
      el('span', { class: 'review-place__wrong' }, wordsOf(place)),
      place.fix ? el('span', { class: 'review-place__fix' }, place.fix) : null,
      state ? stateLine(state, hand) : null,
      say ? sayLine(say) : null,
      isChanged ? pairOf(before, doc.pixels, area) : null));
}
