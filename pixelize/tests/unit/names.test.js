import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { exportNames, fileName } from '../../src/pixelize/app/static/js/names.js';

describe('export names', () => {
  it('say the scale when it is more than one', () => {
    assert.equal(fileName('temple', 1), 'temple-pixel.png');
    assert.equal(fileName('temple', 4), 'temple-pixel-x4.png');
  });

  it('number a name that comes again, so nothing is overwritten in the zip', () => {
    assert.deepEqual(exportNames(['hero', 'slime', 'hero', 'hero'], 2), [
      'hero-pixel-x2.png',
      'slime-pixel-x2.png',
      'hero-pixel-x2-2.png',
      'hero-pixel-x2-3.png',
    ]);
  });
});
