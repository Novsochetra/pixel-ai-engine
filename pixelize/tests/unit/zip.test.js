import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { crc32, zip } from '../../src/pixelize/app/static/js/zip.js';

// Reads a stored zip back through its central directory, as an unzip program would.
function unzip(bytes) {
  const view = new DataView(bytes.buffer);
  const end = bytes.length - 22;
  const count = view.getUint16(end + 10, true);
  let at = view.getUint32(end + 16, true);
  const files = [];
  for (let index = 0; index < count; index += 1) {
    const nameLength = view.getUint16(at + 28, true);
    const size = view.getUint32(at + 24, true);
    const offset = view.getUint32(at + 42, true);
    const name = new TextDecoder().decode(bytes.slice(at + 46, at + 46 + nameLength));
    const start = offset + 30 + view.getUint16(offset + 26, true);
    files.push({ name, text: new TextDecoder().decode(bytes.slice(start, start + size)), crc: view.getUint32(at + 16, true) });
    at += 46 + nameLength;
  }

  return files;
}

describe('zip', () => {
  it('computes the standard CRC-32', () => {
    assert.equal(crc32(new TextEncoder().encode('123456789')), 0xcbf43926);
  });

  it('stores files so they read back whole, with their names and checksums', () => {
    const files = ['temple-pixel.png', 'chest-pixel.png'].map((name) => ({ name, bytes: new TextEncoder().encode(name.repeat(3)) }));

    const read = unzip(zip(files));

    assert.deepEqual(read.map(({ name, text }) => [name, text]), files.map(({ name }) => [name, name.repeat(3)]));
    assert.equal(read[0].crc, crc32(files[0].bytes));
  });
});
