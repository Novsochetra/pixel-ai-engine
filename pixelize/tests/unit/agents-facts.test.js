import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { ageText, fittedSize, groupAgents, shownState, workingCount } from '../../src/pixelize/app/static/js/agents/facts.js';

const NOW = 1_000_000_000;
const MINUTE = 60_000;
const art = (state, minutes) => ({ state, changed: NOW - minutes * MINUTE });
const agent = (id, ...arts) => ({ id, arts });

describe('an agent on the Agents page', () => {
  it('is quiet when it works but has said nothing for a while', () => {
    assert.equal(shownState(art('working', 1), NOW), 'working');
    assert.equal(shownState(art('working', 3), NOW), 'quiet');
    assert.equal(shownState(art('done', 3), NOW), 'done');
  });

  it('says how long ago it changed', () => {
    assert.equal(ageText(NOW + 500, NOW), 'just now');
    assert.equal(ageText(NOW - 42_000, NOW), '42 s ago');
    assert.equal(ageText(NOW - 5 * MINUTE, NOW), '5 min ago');
    assert.equal(ageText(NOW - 130 * MINUTE, NOW), '2 h ago');
  });

  it('moves to Earlier when it is done for long, but never while it needs the person', () => {
    const agents = [agent(1, art('done', 30)), agent(2, art('stuck', 30)), agent(3, art('stuck', 30), art('working', 0))];

    assert.deepEqual(groupAgents(agents, NOW), [['Now', [agents[1], agents[2]]], ['Earlier', [agents[0]]]]);
    assert.deepEqual(groupAgents([], NOW), []);
    assert.equal(workingCount(agents, NOW), 1);
  });
});

describe('art in its frame', () => {
  it('grows by whole steps, so its pixels stay sharp', () => {
    assert.deepEqual(fittedSize({ width: 32, height: 32 }, { width: 280, height: 210 }), { width: 192, height: 192 });
  });

  it('shrinks to fit when it is bigger than the frame', () => {
    assert.deepEqual(fittedSize({ width: 560, height: 100 }, { width: 280, height: 210 }), { width: 280, height: 50 });
  });
});
