import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { centred, fitZoom, toPixel, zoomAround, zoomIn, zoomOut, zoomText } from '../../src/pixelize/app/static/js/view.js';

describe('view', () => {
  it('fits a picture at the largest whole zoom, or shrinks a big one by a whole factor', () => {
    assert.equal(fitZoom(64, 64, 800, 600), 8);
    assert.equal(fitZoom(2000, 1000, 800, 600), 1 / 3);
  });

  it('steps through whole zooms and halves below one', () => {
    assert.equal(zoomIn(4), 6);
    assert.equal(zoomOut(4), 3);
    assert.equal(zoomIn(1 / 4), 1 / 2);
    assert.equal(zoomText(1 / 4), '1/4×');
  });

  it('maps a point on the screen to the pixel under it', () => {
    const view = centred(10, 10, 100, 100, 4);

    assert.deepEqual(view, { zoom: 4, x: 30, y: 30 });
    assert.deepEqual(toPixel(view, 30, 33), { x: 0, y: 0 });
    assert.deepEqual(toPixel(view, 69, 69), { x: 9, y: 9 });
  });

  it('keeps the pixel under the pointer when zooming', () => {
    const view = zoomAround({ zoom: 2, x: 0, y: 0 }, 4, 20, 20);

    assert.deepEqual(toPixel(view, 20, 20), { x: 10, y: 10 });
  });
});
