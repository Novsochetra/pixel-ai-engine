import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { isLive } from '../../src/pixelize/app/static/js/agents/facts.js';
import { createHistory } from '../../src/pixelize/app/static/js/history.js';
import { docOf, recordOf, signatureOf, sortWindows } from '../../src/pixelize/app/static/js/keep/records.js';
import { makeBuffer } from '../../src/pixelize/app/static/js/pixels.js';
import { framesOf } from '../../src/pixelize/app/static/js/player/sheet.js';

const DAY = 24 * 60 * 60 * 1000;

const picture = (more = {}) => ({
  id: 4,
  name: 'raider',
  file: 'the file',
  pixels: makeBuffer(64, 16),
  info: { pixel: 1 },
  history: createHistory(),
  version: 7,
  sheet: { grid: { columns: 4, rows: 1 }, row: 'all', index: 3, strips: [], version: 7 },
  live: { agent: 'Raiders', art: null, id: 9, drawn: 2, version: 7, state: 'working', isLoading: true },
  ...more,
});

describe('a kept picture', () => {
  it('comes back with its number, pixels, frames and agent', () => {
    const before = picture();
    const after = docOf(structuredClone(recordOf('window', before)), 'the original');

    assert.deepEqual([after.id, after.name, after.original, after.pixels], [4, 'raider', 'the original', before.pixels]);
    assert.equal(after.sheet.row, 'all');
    assert.equal(framesOf(after).length, 1);
    assert.equal(isLive(after), true);
    assert.equal(after.live.isLoading, false);
    assert.equal(docOf(recordOf('window', picture({ tiled: true })), null).tiled, true);
    assert.equal(docOf({ ...recordOf('window', before), tiled: undefined }, null).tiled, false);
  });

  it('no longer follows the agent once the user drew on it', () => {
    const drawn = picture({ version: 8 });

    assert.equal(docOf(recordOf('window', drawn), null).live, null);
  });

  it('still knows whose pictures to show beside it, once it is the user\'s own', () => {
    const drawn = picture({ version: 8, from: 'Raiders' });

    assert.equal(docOf(structuredClone(recordOf('window', drawn)), null).from, 'Raiders');
    assert.equal(docOf({ ...recordOf('window', drawn), from: undefined }, null).from, null);
  });

  it('still knows which agent opened it, and whether its last change is saved', () => {
    const openedAfter = (opened) => docOf(structuredClone(recordOf('window', picture({ opened }))), null).opened;

    assert.deepEqual(openedAfter({ by: 'Raiders', saved: 7 }), { by: 'Raiders', saved: 0 });
    assert.deepEqual(openedAfter({ by: 'Raiders', saved: 6 }), { by: 'Raiders', saved: null });
    assert.equal(openedAfter(null), null);
    assert.equal(docOf({ ...recordOf('window', picture()), opened: undefined }, null).opened, null);
    assert.notEqual(signatureOf(picture({ opened: { by: 'Raiders', saved: 7 } })), signatureOf(picture({ opened: { by: 'Raiders', saved: 6 } })));
  });

  it('is written again when it changes, but not for each frame that plays', () => {
    const doc = picture();
    const before = signatureOf(doc);
    doc.sheet.index = 1;
    assert.equal(signatureOf(doc), before);

    doc.sheet.row = 0;
    assert.notEqual(signatureOf(doc), before);
    assert.notEqual(signatureOf(picture({ version: 8 })), before);
  });
});

describe('the windows kept', () => {
  it('come back the last used first, and are let go after a month', () => {
    const now = 100 * DAY;
    const windows = [{ id: 'week', used: now - 7 * DAY }, { id: 'today', used: now }, { id: 'winter', used: now - 31 * DAY }];
    const { waiting, old } = sortWindows(windows, now);

    assert.deepEqual(waiting.map(({ id }) => id), ['today', 'week']);
    assert.deepEqual(old.map(({ id }) => id), ['winter']);
  });
});
