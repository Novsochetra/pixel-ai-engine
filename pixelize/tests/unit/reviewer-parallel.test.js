import assert from 'node:assert/strict';
import { afterEach, describe, it, mock } from 'node:test';
import { undo } from '../../src/pixelize/app/static/js/changes.js';
import { state } from '../../src/pixelize/app/static/js/store.js';
import { docOf, rowsOf } from './art.js';
import { fakePage } from './fake-page.js';
import { reviewerModule } from './reviewer-page.js';
import { open } from './select-tools.js';

const fixes = await reviewerModule('fix');
const records = await reviewerModule('records');
const groups = await reviewerModule('groups');
const place = (number, ...area) => ({ number, area, wrong: 'w', fix: 'f' });
const later = () => new Promise((resolve) => setTimeout(resolve, 3));
const reply = (body) => ({ ok: true, status: 200, json: async () => body });

// Stands in for the server and Claude: it draws one green pixel at the start of each place, then ends.
function claudeOf({ cents = 5, failsAt = null } = {}) {
  const claude = { now: 0, most: 0, asked: 0, done: [] };
  const turnOf = async ({ number, places }) => {
    claude.asked += 1;
    claude.now += 1;
    claude.most = Math.max(claude.most, claude.now);
    await later();
    claude.now -= 1;
    if (number) {
      return { answer: { done: true, fixed: [number], said: `Mended ${number}.`, cents } };
    }

    const [{ number: first, area: [x, y] }] = places;
    const steps = [{ do: 'pixels', colour: '#1ec81e', points: [[x, y]] }];

    return first === failsAt ? { error: 'Busy.' } : { answer: { done: false, number: first, place: first, say: 'I draw', steps, cents } };
  };

  mock.method(globalThis, 'fetch', async (address, { body }) => {
    const query = new URL(address, 'http://pixelize').searchParams;
    if (query.has('job')) {
      turnOf(JSON.parse(body)).then((ended) => claude.done.push({ job: query.get('job'), ...ended }));

      return reply({});
    }

    while (claude.done.length === 0) {
      await later();
    }

    return reply({ done: claude.done.splice(0) });
  });

  return claude;
}

// Places six pixels apart do not touch.
function reviewed(count) {
  const width = count * 6;
  const doc = open(docOf(['r'.repeat(width)]));
  const places = Array.from({ length: count }, (_, i) => place(i + 1, i * 6, 0, i * 6, 0));
  records.setFound(doc, { places, keep: '', area: { x: 0, y: 0, width, height: 1 }, size: `${width}x1` });

  return doc;
}

describe('places fixed at the same time', { skip: !fixes }, () => {
  fakePage();
  afterEach(() => mock.restoreAll());

  it('are at most four of one picture, and all get done in one undo step', async () => {
    const claude = claudeOf();
    const doc = reviewed(7);
    await fixes.fix(doc);
    const { fixed, fixing, outcomes, says } = records.recordOf(doc);
    assert.equal(claude.most, fixes.MOST_AT_ONCE);
    assert.deepEqual(rowsOf(doc.pixels), ['grrrrr'.repeat(7)]);
    assert.deepEqual([fixed.said, fixed.cents, fixing, doc.spot], ['Fixed 7 of 7.', 35, null, null]);
    assert.deepEqual([outcomes[7], says[7]], ['fixed', 'Mended 7.']);

    undo();
    assert.deepEqual(rowsOf(doc.pixels), ['r'.repeat(42)]);
  });

  it('go on when one of them fails', async () => {
    claudeOf({ failsAt: 2 });
    const doc = reviewed(3);
    await fixes.fix(doc);
    const { fixed, outcomes, says } = records.recordOf(doc);

    assert.equal(fixed.said, 'Fixed 2 of 3. Not finished: 1.');
    assert.deepEqual([outcomes[2], says[2]], ['failed', 'Busy.']);
  });

  it('stop together at the limit of cost', async () => {
    const claude = claudeOf({ cents: 30 });
    const doc = reviewed(8);
    await fixes.fix(doc);

    assert.ok(claude.asked < 12);
    assert.match(records.recordOf(doc).says[8], /limit of about 100 cents/);
  });

  it('stop together when the person stops them, and what was drawn stays', async () => {
    claudeOf();
    const doc = reviewed(8);
    const fix = fixes.fix(doc);
    await later();
    fixes.stopFix(doc);
    await fix;

    assert.match(records.recordOf(doc).fixed.said, /You stopped it/);
    assert.equal(records.recordOf(doc).fixing, null);
  });

  it('end well when the picture gets another size', async () => {
    claudeOf();
    const doc = reviewed(2);
    const fix = fixes.fix(doc);
    doc.pixels = docOf(['rr']).pixels;
    await fix;

    assert.equal(records.recordOf(doc).fixing, null);
  });

  it('are the pictures too, each with its own places', async () => {
    const claude = claudeOf();
    const [one, other] = [reviewed(2), reviewed(2)];
    state.docs = [one, other];
    await Promise.all([fixes.fix(one), fixes.fix(other)]);

    assert.equal(claude.most, 4);
    assert.deepEqual([one, other].map((doc) => rowsOf(doc.pixels)[0]), ['grrrrrgrrrrr', 'grrrrrgrrrrr']);
  });
});

describe('places that touch', { skip: !groups }, () => {
  it('go to one Claude, also through a third place', () => {
    const places = [place(1, 0, 0, 5, 5), place(2, 40, 0, 45, 5), place(3, 14, 0, 20, 5), place(4, 7, 0, 12, 5)];

    assert.deepEqual(groups.groupsOf(places).map((group) => group.map(({ number }) => number)), [[1, 3, 4], [2]]);
  });
});
