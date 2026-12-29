import assert from 'node:assert/strict';
import { describe, it } from 'node:test';

const listeners = {};
globalThis.addEventListener = (name, listener) => {
  listeners[name] = listener;
};

// After the stand-in for the browser's own, as the module listens from its start.
const { followServer } = await import('../../src/pixelize/app/static/js/agents/feed.js');
const { frontSignal, page } = await import('../../src/pixelize/app/static/js/front.js');

const settle = () => new Promise((resolve) => setTimeout(resolve, 5));
const untilStopped = (signal) => new Promise((_, stop) => signal.addEventListener('abort', stop));

const useWindow = (id) => {
  globalThis.localStorage = { getItem: () => id };
};

// A server that answers the first request and holds the next one until something changes.
function serverThatHolds() {
  const asked = [];
  globalThis.document = { hidden: false };
  useWindow(page);
  globalThis.fetch = (url, { signal }) => {
    asked.push(url);

    return asked.length > 1 ? untilStopped(signal) : Promise.resolve({ status: 200, json: async () => ({ version: 7 }) });
  };

  return asked;
}

// Two windows with three held requests each took all six a browser allows, so every other request had to wait.
describe('the lines a page keeps open', () => {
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

  // While tiles were drawn on, two windows side by side held all six lines and a stroke waited 20 seconds.
  it('are held for the window in use only, when more are open', async () => {
    const asked = serverThatHolds();
    useWindow('another window');
    followServer('/api/tiles', { onNews: () => {}, onOff: () => {}, isLive: () => true });
    await new Promise((resolve) => setTimeout(resolve, 300));
    assert.deepEqual(asked, ['/api/tiles?seen=0']);

    useWindow(page);
    await new Promise((resolve) => setTimeout(resolve, 400));
    assert.deepEqual(asked, ['/api/tiles?seen=0', '/api/tiles?seen=7']);
  });

  it('are let go at once when another window is used', async () => {
    const asked = serverThatHolds();
    followServer('/api/tiles', { onNews: () => {}, onOff: () => {}, isLive: () => true });
    await settle();
    let hasEnded = false;
    frontSignal().addEventListener('abort', () => {
      hasEnded = true;
    });

    useWindow('another window');
    listeners.storage({ key: 'pixelize-last-used' });
    await settle();
    assert.equal(hasEnded, true);
    assert.equal(asked.length, 2);
  });
});
