import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { crc32, zip } from '../../src/pixelize/app/static/js/zip.js';

describe('zip headers', () => {
  it('put each field where its own header has it', () => {
    // Regression: the first zip writer gave the local header the central header's offsets, so the
    // checksum and sizes landed two bytes off and unzip programs called the file broken.
    const bytes = new TextEncoder().encode('pixel');
    const made = zip([{ name: 'a.png', bytes }]);
    const view = new DataView(made.buffer);
    const central = 30 + 5 + bytes.length;

    assert.equal(view.getUint32(14, true), crc32(bytes));
    assert.equal(view.getUint32(22, true), bytes.length);
    assert.equal(view.getUint32(central + 16, true), crc32(bytes));
    assert.equal(view.getUint32(central + 24, true), bytes.length);
  });
});
