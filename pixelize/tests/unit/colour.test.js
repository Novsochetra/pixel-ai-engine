import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { CLEAR, pickedColour } from '../../src/pixelize/app/static/js/colour.js';

describe('colour', () => {
  it('picks a colour solid, and a clear pixel as clear so that button erases', () => {
    assert.deepEqual(pickedColour([10, 20, 30, 128]), [10, 20, 30, 255]);
    assert.deepEqual(pickedColour([10, 20, 30, 0]), CLEAR);
  });
});
