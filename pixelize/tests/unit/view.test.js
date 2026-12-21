import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { centred, fitZoom, followShare, isNotch, pinchView, settleZoom, toPixel, viewBetween, wheelZoom, zoomAround, zoomIn, zoomOut, zoomText } from '../../src/pixelize/app/static/js/view.js';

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

  it('follows a pinch through any zoom, up to the largest', () => {
    const start = { zoom: 2, x: 0, y: 0 };
    const from = [{ x: 0, y: 0 }, { x: 100, y: 0 }];

    assert.equal(pinchView(start, from, [{ x: 0, y: 0 }, { x: 130, y: 0 }]).zoom, 2.6);
    assert.equal(pinchView(start, from, [{ x: 0, y: 0 }, { x: 9000, y: 0 }]).zoom, 64);
  });

  it('zooms by how far the fingers spread and keeps the spot between them under them', () => {
    const start = { zoom: 2, x: 0, y: 0 };
    const view = pinchView(start, [{ x: 40, y: 20 }, { x: 60, y: 20 }], [{ x: 30, y: 20 }, { x: 70, y: 20 }]);

    assert.equal(view.zoom, 4);
    assert.deepEqual(toPixel(view, 50, 20), toPixel(start, 50, 20));
  });

  it('moves the view with two fingers that drag without spreading', () => {
    const view = pinchView({ zoom: 4, x: 0, y: 0 }, [{ x: 0, y: 0 }, { x: 20, y: 0 }], [{ x: 10, y: 30 }, { x: 30, y: 30 }]);

    assert.deepEqual(view, { zoom: 4, x: 10, y: 30 });
  });

  it('moves between two views and keeps the zoom point still all the way', () => {
    const from = { zoom: 2, x: 0, y: 0 };
    const to = zoomAround(from, 8, 40, 20);
    const half = viewBetween(from, to, 0.5);

    assert.deepEqual(viewBetween(from, to, 0), from);
    assert.deepEqual(viewBetween(from, to, 1), to);
    assert.ok(half.zoom > 2 && half.zoom < 8);
    assert.ok(Math.abs(40 - half.x - (40 - from.x) * (half.zoom / from.zoom)) < 1e-9);
    assert.ok(Math.abs(20 - half.y - (20 - from.y) * (half.zoom / from.zoom)) < 1e-9);
  });

  it('slides the view when only its place changes', () => {
    const half = viewBetween({ zoom: 4, x: 0, y: 0 }, { zoom: 4, x: 100, y: 0 }, 0.5);

    assert.equal(half.zoom, 4);
    assert.equal(half.x, 50);
  });

  it('arrives at the goal itself once what is left is too small to see', () => {
    const goal = { zoom: 4, x: 0, y: 0 };

    assert.equal(viewBetween({ zoom: 4.0001, x: 0.2, y: 0 }, goal, 0.1), goal);
  });

  it('covers the same way in two short frames as in one long one', () => {
    const left = (elapsed) => 1 - followShare(elapsed);

    assert.ok(Math.abs(left(8) * left(8) - left(16)) < 1e-9);
    assert.equal(followShare(-5), 0);
  });

  it('follows a pinch as far as the fingers spread, and holds a hard swipe back', () => {
    const pinch = { deltaY: -10, deltaMode: 0, ctrlKey: true };

    assert.ok(Math.abs(wheelZoom(2, pinch) - 2 * Math.exp(0.1)) < 1e-9);
    assert.equal(wheelZoom(2, { deltaY: 900, deltaMode: 0 }), 2 * 2 ** -0.5);
    assert.equal(wheelZoom(64, pinch), 64);
  });

  it('tells a mouse notch from a trackpad', () => {
    assert.ok(isNotch({ deltaY: -100, deltaMode: 0 }));
    assert.ok(isNotch({ deltaY: 3, deltaMode: 1 }));
    assert.ok(!isNotch({ deltaY: 12, deltaMode: 0 }));
  });

  it('settles a wheel zoom on a whole zoom further on, never back where it began', () => {
    assert.equal(settleZoom(1, 1.05), 2);
    assert.equal(settleZoom(8, 7.5), 6);
    assert.equal(settleZoom(1 / 3, 0.34), 1 / 2);
    assert.equal(settleZoom(2, 11), 12);
    assert.equal(settleZoom(4, 4), 4);
    assert.equal(settleZoom(64, 64), 64);
    assert.equal(settleZoom(2, 2.1, 0.15), 2);
  });

  it('shows a zoom on its way with one decimal', () => {
    assert.equal(zoomText(2.7182), '2.7×');
    assert.equal(zoomText(3), '3×');
  });
});
