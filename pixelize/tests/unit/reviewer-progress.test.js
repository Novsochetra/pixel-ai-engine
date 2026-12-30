import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { reviewerModule } from './reviewer-page.js';

const progress = await reviewerModule('progress');
const rows = await reviewerModule('place-row');
const turn = (more) => ({ steps: [], cents: 5, say: 'I look', ...more });

describe('how far a fix is', { skip: !progress }, () => {
  const hand = progress?.startHand([{ number: 1 }, { number: 3 }], 1000);
  const fixingOf = (...hands) => ({ numbers: [1, 2, 3, 4], hands: { ...hands } });

  it('names the place Claude works on, and what it says', () => {
    const next = progress.nextStep(hand, turn({ place: 3 }), 2000);

    assert.deepEqual([next.place, next.does, next.say, next.seen, next.since], [3, 'looks here', 'I look', [3], 2000]);
    assert.equal(progress.nextStep(next, turn({ place: 3, steps: [{}] }), 3000).does, 'changed it, now checks');
  });

  it('says what Claude thinks about, then where it draws', () => {
    const thinks = progress.nextPart(hand, { title: 'Looking at the edge' }, 2000);
    const draws = progress.nextPart(thinks, { place: 3, say: 'I make it dark', draws: true }, 3000);

    assert.deepEqual([thinks.say, thinks.place, thinks.since], ['Looking at the edge', 1, 1000]);
    assert.deepEqual([draws.does, draws.say, draws.place, draws.since], ['draws here', 'I make it dark', 3, 3000]);
    assert.equal(progress.nextPart(draws, { steps: [{}] }, 4000), draws);
  });

  it('stays at the last place when Claude names none, or one that is not in its list', () => {
    const next = progress.nextStep(hand, turn({ place: 3 }), 0);

    assert.equal(progress.nextStep(next, turn({ place: 9 }), 0).place, 3);
    assert.equal(progress.nextStep(next, turn({ place: null }), 0).place, 3);
  });

  it('gives each place its state while several work', () => {
    const fixing = fixingOf(progress.nextStep(progress.nextStep(hand, turn({ place: 1 }), 0), turn({ place: 3 }), 0), { numbers: [2], isOver: true });
    const states = [1, 2, 3, 4].map((number) => progress.stateOf({ fixing, outcomes: { 2: 'fixed' } }, number, number === 2));

    assert.deepEqual(states, ['Had its turn', 'Fixed', 'Claude looks here', 'Waits for its turn']);
    assert.equal(progress.stateOf({ fixing, outcomes: {} }, 5, false), '');
  });

  it('tells all the places at work, and what all have cost', () => {
    const fixing = fixingOf({ place: 4, cents: 2.1 }, { place: 1, cents: 3.2 }, { place: 2, cents: 1, isOver: true }, { place: 3, cents: 0 });

    assert.equal(progress.workText(fixing), 'works on places 1, 3 and 4');
    assert.equal(progress.centsOf(fixing), 6.3);
    assert.equal(progress.workText(fixingOf({ place: 4 })), 'works on place 4');
  });

  it('says what became of each place, by its pixels first', () => {
    const outcomes = { ...progress.outcomesOf({ numbers: [1, 2] }, [1]), 4: 'failed' };
    const stateOf = (number, isChanged) => progress.stateOf({ fixing: null, outcomes }, number, isChanged);

    assert.deepEqual([stateOf(1, true), stateOf(1, false)], ['Fixed', '']);
    assert.deepEqual([stateOf(2, false), stateOf(3, true), stateOf(4, false)], ['Left as it was', 'Changed', 'Not finished']);
  });

  it('counts the time of a step', () => {
    assert.equal(progress.clockText(1000, 66_000), '1:05');
    assert.equal(progress.clockText(1000, 0), '0:00');
  });
});

describe('the before and after of a place', { skip: !rows }, () => {
  it('shows a little around it, inside the picture', () => {
    assert.deepEqual(rows.aroundPlace({ area: [2, 10, 5, 12] }, { width: 8, height: 40 }), { x: 0, y: 6, width: 8, height: 11 });
  });
});
