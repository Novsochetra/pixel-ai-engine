import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { recordAgent, stepAgent } from '../../src/pixelize/app/static/js/claude/agent-history.js';
import { drawSteps } from '../../src/pixelize/app/static/js/claude/steps.js';
import { colourAt, makeBuffer } from '../../src/pixelize/app/static/js/pixels.js';

const dot = (pixels, colour, points) => drawSteps(pixels, [{ do: 'pixels', colour, points }]);

describe('agent drawing history', () => {
  it('keeps another agent’s overlapping pixels when undoing and redoing', () => {
    const empty = makeBuffer(3, 1);
    const red = dot(empty, '#ff0000', [[0, 0], [1, 0]]);
    const blue = dot(red, '#0000ff', [[1, 0]]);
    const doc = { pixels: blue };
    recordAgent(doc, 'Codex', empty, red);
    recordAgent(doc, 'Claude', red, blue);

    const undo = stepAgent(doc, 'Codex', false);
    assert.equal(undo.skipped, 1);
    assert.deepEqual(colourAt(undo.pixels, 1, 0), [0, 0, 255, 255]);
    assert.deepEqual(colourAt(undo.pixels, 0, 0), [0, 0, 0, 0]);

    doc.pixels = undo.pixels;
    const redo = stepAgent(doc, 'Codex', true);
    assert.equal(redo.applied, 1);
    assert.deepEqual(colourAt(redo.pixels, 0, 0), [255, 0, 0, 255]);
    assert.deepEqual(colourAt(redo.pixels, 1, 0), [0, 0, 255, 255]);
  });

  it('refuses to undo a pass after the picture changes size', () => {
    const empty = makeBuffer(2, 1);
    const doc = { pixels: makeBuffer(3, 1) };
    recordAgent(doc, 'Codex', empty, dot(empty, '#ff0000', [[0, 0]]));

    assert.throws(() => stepAgent(doc, 'Codex', false), /size changed/);
  });
});
