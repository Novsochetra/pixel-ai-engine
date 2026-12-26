import assert from 'node:assert/strict';
import { beforeEach, describe, it } from 'node:test';
import { runCommand } from '../../src/pixelize/app/static/js/claude/commands.js';
import { closeDoc } from '../../src/pixelize/app/static/js/documents.js';
import { makeBuffer } from '../../src/pixelize/app/static/js/pixels.js';
import { state } from '../../src/pixelize/app/static/js/store.js';

const AGENT = 'Temple tiles';

const picture = (id, more = {}) => ({
  id,
  name: `tile ${id}`,
  pixels: makeBuffer(2, 2),
  version: 3,
  opened: { by: AGENT, saved: 3 },
  ...more,
});

const close = (id, agent = AGENT) => runCommand({ do: 'close', picture: id, agent });
const openIds = () => state.docs.map(({ id }) => id);

beforeEach(() => {
  const element = { dataset: {}, append() {}, replaceChildren() {}, setAttribute() {}, addEventListener() {} };
  globalThis.document = { getElementById: () => element, createElement: () => element };
  Object.assign(state, { docs: [picture(1), picture(2), picture(3)], activeId: 3 });
});

describe('an agent that closes a picture', () => {
  it('closes its own, once it is saved, and leaves the one the user sees', async () => {
    assert.deepEqual(await close(1), { picture: 1, name: 'tile 1' });
    assert.deepEqual(openIds(), [2, 3]);
    assert.equal(state.activeId, 3);
  });

  it('leaves a picture that the user or another agent opened', async () => {
    state.docs[0].opened = null;

    await assert.rejects(close(1), /You did not open tile 1/);
    await assert.rejects(close(2, 'Bosses'), /You did not open tile 2/);
    await assert.rejects(close(2, ''), /You did not open tile 2/);
    assert.deepEqual(openIds(), [1, 2, 3]);
  });

  it('leaves a picture changed since it was saved, by anyone, until that is saved too', async () => {
    state.docs[0].version = 5;
    await assert.rejects(close(1), /not saved/);

    await runCommand({ do: 'saved', picture: 1, version: 4 });
    await assert.rejects(close(1), /not saved/);

    await runCommand({ do: 'saved', picture: 1, version: 5 });
    await close(1);
    assert.deepEqual(openIds(), [2, 3]);
  });

  it('finds its own pictures in the list', async () => {
    state.docs[0].opened = null;
    const { pictures } = await runCommand({ do: 'list' });

    assert.deepEqual(pictures.map(({ openedBy }) => openedBy), [null, AGENT, AGENT]);
  });
});

describe('closing a picture', () => {
  it('shows the next one only when the closed one was showing', () => {
    closeDoc(1);
    assert.equal(state.activeId, 3);

    closeDoc(3);
    assert.equal(state.activeId, 2);

    closeDoc(2);
    assert.equal(state.activeId, null);
  });
});
