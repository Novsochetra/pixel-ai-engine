// How far a fix is, and what became of each place. No imports, so it stays plain.
//
// `fixing` holds `numbers`, the places asked for, and `hands`: each is one Claude with its own group
// of places. A finished hand stays, as what it cost still counts.

export const startProgress = (groups) => ({ numbers: groups.flat().map(({ number }) => number), isAlone: groups.length === 1, hands: {} });

export const startHand = (group, now) => ({ numbers: group.map(({ number }) => number), place: group[0].number, seen: [], does: 'reads what to fix', say: '', since: now, cents: 0, isOver: false });

export const handsAtWork = ({ hands }) => Object.values(hands).filter(({ isOver }) => !isOver);

export const centsOf = ({ hands }) => Math.round(Object.values(hands).reduce((sum, { cents }) => sum + cents, 0) * 10) / 10;

// Claude can leave out the place, or name one that is not in its list: then it is still at the last one.
const placeNow = (hand, { place }) => (hand.numbers.includes(place) ? place : hand.place);

// What Claude tells while it works: what it thinks about, or where it goes and what it does there.
export function nextPart(hand, part, now) {
  if (part.title) {
    return { ...hand, say: part.title };
  }

  if (part.say === undefined) {
    return hand;
  }

  const place = placeNow(hand, part);
  const seen = hand.seen.includes(place) ? hand.seen : [...hand.seen, place];

  return { ...hand, place, seen, does: part.draws ? 'draws here' : 'looks here', say: part.say, since: now };
}

export function nextStep(hand, turn, now) {
  const place = placeNow(hand, turn);

  return {
    ...hand,
    cents: turn.cents,
    place,
    seen: hand.seen.includes(place) ? hand.seen : [...hand.seen, place],
    does: turn.steps.length ? 'changed it, now checks' : 'looks here',
    say: turn.say ?? '',
    since: now,
  };
}

export const outcomesOf = (hand, fixed) =>
  Object.fromEntries(hand.numbers.map((number) => [number, fixed.includes(number) ? 'fixed' : 'left']));

export const handAt = (fixing, number) => (fixing ? handsAtWork(fixing).find(({ place }) => place === number) : undefined);

function stateInFix(fixing, number) {
  const hand = handsAtWork(fixing).find(({ numbers }) => numbers.includes(number));
  if (hand?.place === number) {
    return `Claude ${hand.does}`;
  }

  return hand?.seen.includes(number) ? 'Had its turn' : 'Waits for its turn';
}

const ENDS = { fixed: 'Fixed', left: 'Changed, but Claude is not sure it is better', failed: 'Changed, but not finished' };
const ENDS_UNCHANGED = { left: 'Left as it was', failed: 'Not finished' };

// What the pixels say goes first: after an undo nothing is fixed any more.
export function stateOf({ fixing, outcomes }, number, isChanged) {
  if (fixing?.numbers.includes(number) && !outcomes[number]) {
    return stateInFix(fixing, number);
  }

  return isChanged ? (ENDS[outcomes[number]] ?? 'Changed') : (ENDS_UNCHANGED[outcomes[number]] ?? '');
}

// Where the view goes: with one Claude to each place in turn, else to all the places once.
export const placesInView = (fixing) => (fixing.isAlone ? handsAtWork(fixing).map(({ place }) => place) : fixing.numbers);

export const doneCount = ({ fixing, outcomes }) => fixing.numbers.filter((number) => outcomes[number]).length;

function listOf(numbers) {
  const last = numbers.at(-1);

  return numbers.length > 1 ? `places ${numbers.slice(0, -1).join(', ')} and ${last}` : `place ${last}`;
}

export function workText(fixing) {
  const places = handsAtWork(fixing).map(({ place }) => place).sort((one, other) => one - other);

  return places.length ? `works on ${listOf(places)}` : 'begins';
}

export function clockText(since, now) {
  const seconds = Math.max(0, Math.floor((now - since) / 1000));

  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`;
}
