import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { ageText, fittedSize, groupAgents, isLive, shownState, watchedArt, workingCount } from '../../src/pixelize/app/static/js/agents/facts.js';
import { createHistory } from '../../src/pixelize/app/static/js/history.js';
import { makeBuffer } from '../../src/pixelize/app/static/js/pixels.js';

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

describe('a tab that watches an agent', () => {
  const walk = { name: 'walk', width: 32 };
  const punch = { name: 'punch', width: 32 };
  const agents = [{ name: 'Raiders', arts: [walk, punch, { name: 'planned' }] }];

  it('goes with the agent to its newest art that has a picture', () => {
    assert.equal(watchedArt({ agent: 'Raiders', art: null }, agents), punch);
  });

  it('stays with one art when that one was chosen', () => {
    assert.equal(watchedArt({ agent: 'Raiders', art: 'walk' }, agents), walk);
  });

  it('has nothing to show from an agent or art that is gone', () => {
    assert.equal(watchedArt({ agent: 'Boats', art: null }, agents), null);
    assert.equal(watchedArt({ agent: 'Raiders', art: 'kick' }, agents), null);
  });

  it('is live until the user changes the picture, from the first pixel of a stroke', () => {
    const doc = { live: { version: 3 }, version: 3, history: createHistory() };
    assert.equal(isLive(doc), true);
    assert.equal(isLive({ ...doc, live: null }), false);
    assert.equal(isLive({ ...doc, version: 4 }), false);

    doc.history.record(makeBuffer(2, 2));
    assert.equal(isLive(doc), false);
  });
});
