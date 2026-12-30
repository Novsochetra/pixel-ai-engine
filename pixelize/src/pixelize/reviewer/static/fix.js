import { rectOf } from '/js/select/part.js';
import { state } from '/js/store.js';
import { showToast } from '/js/toast.js';
import { keepBefore } from '/js/work/before.js';
import { endSpot, setSpot } from '/js/work/spot.js';
import { eachAtOnce, groupsOf } from './groups.js';
import { fixGroup } from './hand.js';
import { movedPlaces } from './marks.js';
import { centsOf, handsAtWork, nextPart, nextStep, outcomesOf, startHand, startProgress, workText } from './progress.js';
import { recordOf, setRecord } from './records.js';

// More at once costs the credit faster than a person can follow; the server also holds all pictures
// together to its own limit.
export const MOST_AT_ONCE = 4;
const STOPPED = 'You stopped it. Each drawing that was whole stays. The step it was in can cost a few cents more.';
const stops = new WeakMap();

// With a place chosen, only that one is fixed.
export function placesToFix({ found, chosen }) {
  const local = movedPlaces(found.places, { x: -found.area.x, y: -found.area.y });

  return local.map((place, index) => ({ ...place, number: index + 1 })).filter(({ number }) => chosen === null || number === chosen + 1);
}

// One Claude alone says over the picture what it does, as a phone hides the panel; several would talk
// through each other.
function saidOver(fixing) {
  const [hand, ...others] = handsAtWork(fixing);

  return hand?.say && !others.length ? { who: 'Claude', does: `says: ${hand.say}` } : { who: 'Claude', does: workText(fixing) };
}

// Each Claude has its own mark on the canvas, at the place it works on.
function showHand(doc, id, hand) {
  const { fixing, found } = recordOf(doc);
  const next = { ...fixing, hands: { ...fixing.hands, [id]: hand } };
  setRecord(doc, { fixing: next });
  // Of another size now, the picture has no places any more.
  if (!found) {
    return;
  }

  const marks = handsAtWork(next).map(({ place, does }) => ({ area: rectOf(found.places[place - 1].area), text: `Claude ${does}` }));
  setSpot(doc, { ...saidOver(next), area: marks[0]?.area ?? found.area, marks });
}

function endHand(doc, id, { said, cents, outcomes }) {
  const { fixing, ...record } = recordOf(doc);
  const hand = fixing.hands[id];
  const says = Object.fromEntries(hand.numbers.map((number) => [number, said]));
  setRecord(doc, { outcomes: { ...record.outcomes, ...outcomes }, says: { ...record.says, ...says } });
  showHand(doc, id, { ...hand, cents: cents ?? hand.cents, isOver: true });
}

// One that fails does not stop the others.
async function work(run, group) {
  const { doc, signal } = run;
  const id = group[0].number;
  if (signal.aborted) {
    return;
  }

  showHand(doc, id, startHand(group, Date.now()));
  const handOf = () => recordOf(doc).fixing.hands[id];
  try {
    const { fixed, said, cents } = await fixGroup(run, group, {
      onPart: (part) => showHand(doc, id, nextPart(handOf(), part, Date.now())),
      onTurn: (turn) => showHand(doc, id, nextStep(handOf(), turn, Date.now())),
    });
    endHand(doc, id, { said, cents, outcomes: outcomesOf(handOf(), fixed) });
  } catch (error) {
    const outcomes = Object.fromEntries(group.map(({ number }) => [number, 'failed']));
    endHand(doc, id, { said: signal.aborted ? '' : error.message, outcomes });
  }
}

export function endText({ fixing, outcomes }) {
  const count = (outcome) => fixing.numbers.filter((number) => outcomes[number] === outcome).length;
  const others = [['Left as it was', count('left')], ['Not finished', count('failed')]].filter(([, many]) => many > 0);

  return [`Fixed ${count('fixed')} of ${fixing.numbers.length}.`, ...others.map(([name, many]) => `${name}: ${many}.`)].join(' ');
}

function end(doc, isStopped) {
  const record = recordOf(doc);
  const said = isStopped ? STOPPED : endText(record);
  stops.delete(doc);
  setRecord(doc, { fixed: { said, cents: centsOf(record.fixing) }, fixing: null });
  if (state.docs.includes(doc)) {
    showToast(`${doc.name}: ${said}`);
  }

  endSpot(doc);
}

const without = (map, numbers) => Object.fromEntries(Object.entries(map).filter(([number]) => !numbers.includes(Number(number))));

export async function fix(doc) {
  const record = recordOf(doc);
  if (!record.found || record.isBusy || record.fixing) {
    return;
  }

  const stop = new AbortController();
  const groups = groupsOf(placesToFix(record));
  const fixing = startProgress(groups);
  const { numbers } = fixing;
  const { area, size, keep } = record.found;
  stops.set(doc, stop);
  keepBefore(doc, doc.pixels);
  setRecord(doc, { fixing, fixed: null, error: '', outcomes: without(record.outcomes, numbers), says: without(record.says, numbers) });

  const spent = () => centsOf(recordOf(doc).fixing);
  const run = { doc, area, size, keep, spent, what: record.what || doc.name, signal: stop.signal, version: null };
  await eachAtOnce(groups, MOST_AT_ONCE, (group) => work(run, group));
  end(doc, stop.signal.aborted);
}

export const stopFix = (doc) => stops.get(doc)?.abort();
