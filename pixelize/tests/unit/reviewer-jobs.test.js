import assert from 'node:assert/strict';
import { afterEach, beforeEach, describe, it, mock } from 'node:test';
import { reviewerModule } from './reviewer-page.js';

const jobs = await reviewerModule('jobs');
const reply = (body, status = 200) => ({ ok: status === 200, status, json: async () => body });

// Stands in for the server: starts are answered at once, and `finish` ends jobs.
function serverOf() {
  const server = { started: [], open: 0, most: 0, finish: () => {}, startStatus: 200 };
  mock.method(globalThis, 'fetch', async (address) => {
    const { pathname, searchParams } = new URL(address, 'http://pixelize');
    if (pathname.endsWith('/start')) {
      server.started.push(searchParams.get('job'));

      return reply({ detail: 'No.' }, server.startStatus);
    }

    server.open += 1;
    server.most = Math.max(server.most, server.open);
    const done = await new Promise((resolve) => { server.finish = resolve; });
    server.open -= 1;

    return reply({ done });
  });

  return server;
}

const settled = () => new Promise((resolve) => setImmediate(resolve));

describe('many fixes at once', { skip: !jobs }, () => {
  let server;
  beforeEach(() => { server = serverOf(); });
  afterEach(() => mock.restoreAll());

  it('all start at once, and wait in one request', async () => {
    const asked = Array.from({ length: 12 }, () => jobs.askClaude('fix', { body: '{}' }));
    await settled();
    assert.equal(server.started.length, 12);

    const [first, ...others] = server.started;
    server.finish([{ job: others[4], answer: { said: 'fifth' } }]);
    assert.deepEqual(await asked[5], { said: 'fifth' });

    await settled();
    server.finish([first, ...others].map((job) => ({ job, answer: { said: 'done' } })));
    await Promise.all(asked);
    assert.equal(server.most, 1);
  });

  it('tell what they do before they end', async () => {
    const parts = [];
    const asked = jobs.askClaude('fix', { onPart: (part) => parts.push(part) });
    await settled();
    const [job] = server.started;
    server.finish([{ job, part: { title: 'Looking' } }, { job: 'stopped', part: { title: 'late' } }, { job, part: { steps: [1] } }]);
    await settled();
    server.finish([{ job, answer: { done: true } }]);

    assert.deepEqual(await asked, { done: true });
    assert.deepEqual(parts, [{ title: 'Looking' }, { steps: [1] }]);
  });

  it('fail alone', async () => {
    const [bad, good] = [jobs.askClaude('fix', {}), jobs.askClaude('fix', {})];
    await settled();
    server.finish([{ job: server.started[0], error: 'The credit is used up.' }]);
    await assert.rejects(bad, /used up/);

    await settled();
    server.finish([{ job: server.started[1], answer: { done: true } }]);
    assert.deepEqual(await good, { done: true });
  });

  it('say so when they cannot start, or are stopped', async () => {
    server.startStatus = 400;
    await assert.rejects(jobs.askClaude('fix', {}), /No\./);

    server.startStatus = 200;
    const stop = new AbortController();
    const asked = jobs.askClaude('fix', { signal: stop.signal });
    stop.abort();
    await assert.rejects(asked, { name: 'AbortError' });
    server.finish([]);
  });
});
