import assert from 'node:assert/strict';
import { afterEach, beforeEach, describe, it } from 'node:test';
import { agentOf, artBeside, artsOf } from '../../src/pixelize/app/static/js/agents/arts.js';
import { hasArtBeside, switchArt } from '../../src/pixelize/app/static/js/agents/switch.js';
import { state } from '../../src/pixelize/app/static/js/store.js';
import { docOf } from './art.js';
import { fakePage } from './fake-page.js';

const art = (id, name) => ({ id, name, width: 2, height: 1, drawn: 1, state: 'done', changed: 0 });
const [wall, floor, roof] = [art(3, 'wall'), art(5, 'floor'), art(8, 'roof')];
// The agent went back to the wall last.
const temple = { id: 1, name: 'Temple', arts: [floor, { id: 9, name: 'planned' }, roof, wall] };
const agents = [temple, { id: 2, name: 'Boats', arts: [art(4, 'oar')] }];

const live = (more = {}) => ({ agent: 'Temple', art: null, id: 3, drawn: 1, version: 0, state: 'done', isLoading: true, ...more });
const tab = (id, name, more) => docOf(['rb'], { id, name, ...more });

describe('the pictures of the agent a tab came from', () => {
  it('stay in one order while the agent goes from one to another, without those not drawn yet', () => {
    assert.deepEqual(artsOf(temple).map(({ name }) => name), ['wall', 'floor', 'roof']);
  });

  it('are known from the tab: live, no longer live, or opened by the agent itself', () => {
    assert.equal(agentOf({ live: { agent: 'Temple' } }, agents), temple);
    assert.equal(agentOf({ live: null, from: 'Temple' }, agents), temple);
    assert.equal(agentOf({ live: null, from: null, opened: { by: 'Temple' } }, agents), temple);
    assert.equal(agentOf({ live: null, from: null, opened: null }, agents), null);
    assert.equal(agentOf(null, agents), null);
  });

  it('end at the first and the last', () => {
    const doc = { name: 'floor', from: 'Temple' };

    assert.deepEqual([artBeside(doc, agents, -1), artBeside(doc, agents, 1)], [wall, roof]);
    assert.equal(artBeside({ ...doc, name: 'roof' }, agents, 1), null);
    assert.equal(artBeside({ ...doc, name: 'my own' }, agents, 1), null);
  });

  it('count on from the one just chosen, while that one still loads', () => {
    assert.equal(artBeside({ name: 'wall', live: { agent: 'Temple', art: 'floor' } }, agents, 1), roof);
  });
});

describe('going to another picture of the agent', () => {
  beforeEach(() => Object.assign(state, { agents, activeId: 1 }));
  afterEach(() => Object.assign(state, { agents: [], docs: [], activeId: null }));

  it('keeps to one tab when the user only looked', async () => {
    const doc = tab(1, 'wall', { live: live() });
    state.docs = [doc];
    await switchArt(floor);

    assert.equal(doc.live.art, 'floor');
    assert.equal(state.docs.length, 1);
    assert.equal(hasArtBeside(1), true);
  });

  it('goes back to the tab the user drew on, and leaves it as it is', async () => {
    const drawnOn = tab(2, 'floor', { from: 'Temple', version: 4 });
    const doc = tab(1, 'wall', { live: live() });
    state.docs = [doc, drawnOn];
    await switchArt(floor);

    assert.equal(state.activeId, 2);
    assert.equal(doc.live.art, null);
  });

  it('never takes the tab of a picture that was reviewed', async (context) => {
    const doc = tab(1, 'wall', { live: live(), isUsed: true });
    state.docs = [doc];
    const asked = context.mock.method(globalThis, 'fetch', async () => ({ ok: false }));
    fakePage();
    await switchArt(floor);

    assert.equal(doc.live.art, null);
    assert.equal(asked.mock.calls[0].arguments[0], '/api/agents/picture?art=5&drawn=1');
  });
});
