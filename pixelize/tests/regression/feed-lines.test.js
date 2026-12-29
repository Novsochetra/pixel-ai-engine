import assert from 'node:assert/strict';
import { afterEach, describe, it } from 'node:test';
import { followServer } from '../../src/pixelize/app/static/js/agents/feed.js';

const settle = () => new Promise((resolve) => setTimeout(resolve, 5));
const never = () => new Promise(() => {});

// A server that answers the first request and holds the next one until something changes.
function serverThatHolds() {
  const asked = [];
  globalThis.document = { hidden: false };
  globalThis.fetch = (url) => {
    asked.push(url);

    return asked.length > 1 ? never() : Promise.resolve({ status: 200, json: async () => ({ version: 7 }) });
  };

  return asked;
}

// Two windows with three held requests each took all six a browser allows, so every other request had to wait.
describe('the lines a page keeps open', () => {
  const { fetch, document } = globalThis;
  afterEach(() => Object.assign(globalThis, { fetch, document }));

  it('are held for the page that shows', async () => {
    const asked = serverThatHolds();
    followServer('/api/tiles', { onNews: () => {}, onOff: () => {}, isLive: () => true });
    await settle();

    assert.deepEqual(asked, ['/api/tiles?seen=0', '/api/tiles?seen=7']);
  });

  it('are not held for a page that does not show, until it does', async () => {
    const asked = serverThatHolds();
    let isLive = false;
    followServer('/api/tiles', { onNews: () => {}, onOff: () => {}, isLive: () => isLive });
    await settle();
    assert.deepEqual(asked, ['/api/tiles?seen=0']);

    isLive = true;
    await new Promise((resolve) => setTimeout(resolve, 400));
    assert.deepEqual(asked, ['/api/tiles?seen=0', '/api/tiles?seen=7']);
  });
});
