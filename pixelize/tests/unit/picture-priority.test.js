import assert from 'node:assert/strict';
import test from 'node:test';

import { pictureAt } from '../../src/pixelize/app/static/js/tiles/pictures.js';

test('a picture asks to come first, before its address starts the load', async (context) => {
  const steps = [];
  globalThis.Image = class {
    set fetchPriority(value) {
      steps.push(value);
    }

    set src(value) {
      steps.push(value);
    }

    decode() {
      return Promise.resolve();
    }
  };
  context.after(() => delete globalThis.Image);

  await pictureAt('/room');

  assert.deepEqual(steps, ['high', '/room']);
});
