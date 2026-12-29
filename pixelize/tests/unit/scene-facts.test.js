import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { boxAround, boxBetween, boxInView, chosenLayers, layerAt, layersInside, rowsOf, stillThere } from '../../src/pixelize/app/static/js/scenes/facts.js';
import { hasUnsentPart, linkToPart, showsPart } from '../../src/pixelize/app/static/js/scenes/linked.js';
import { frameShown, placed, signAt, signsOf } from '../../src/pixelize/app/static/js/scenes/tags.js';

const layer = (id, more = {}) => ({ id, picture: 1, x: 0, y: 0, group: null, is_hidden: false, is_locked: false, is_mirrored: false, ...more });
const picture = { id: 1, width: 10, height: 20, colours: 4 };
const sceneOf = (...layers) => ({ layers, groups: [{ id: 9, is_hidden: false, is_locked: false }], pictures: [picture], marks: [], notes: [],
  frame_x: 0, frame_y: 0, frame_width: 384, frame_height: 216, is_frame_shown: true });
const everywhere = () => true;
const idsOf = (rows) => rows.map(({ row }) => row.id);

describe('the layers of a scene', () => {
  it('gives the front one under the pointer', () => {
    assert.equal(layerAt(sceneOf(layer(2), layer(3)), { x: 5, y: 5 }, everywhere).id, 3);
    assert.equal(layerAt(sceneOf(layer(2)), { x: 10, y: 5 }, everywhere), null);
  });

  it('lets a press through a hidden or locked layer, and through a locked group', () => {
    const scene = sceneOf(layer(2), layer(3, { is_locked: true }), layer(4, { is_hidden: true }), layer(5, { group: 9 }));
    scene.groups[0].is_locked = true;

    assert.equal(layerAt(scene, { x: 5, y: 5 }, everywhere).id, 2);
    assert.deepEqual(layersInside(scene, { left: 0, top: 0, right: 5, bottom: 5 }).map(({ id }) => id), [2]);
  });

  it('asks for the pixel as the mirrored picture shows it', () => {
    const asked = [];
    layerAt(sceneOf(layer(2, { x: 100, is_mirrored: true })), { x: 101.5, y: 3 }, (_, x, y) => asked.push([x, y]));

    assert.deepEqual(asked, [[8, 3]]);
  });

  it('lists them from the front, a group over its layers, and hides those of a folded one', () => {
    const scene = sceneOf(layer(2), layer(3, { group: 9 }), layer(4, { group: 9 }), layer(5, { x: 900 }));

    assert.deepEqual(idsOf(rowsOf(scene, { folded: new Set() })), [5, 9, 4, 3, 2]);
    assert.deepEqual(idsOf(rowsOf(scene, { folded: new Set([9]) })), [5, 9, 2]);
    assert.deepEqual(idsOf(rowsOf(scene, { folded: new Set(), seen: { left: 0, top: 0, right: 384, bottom: 216 } })), [9, 4, 3, 2]);
  });

  it('chooses all of a group with it, and forgets what is gone', () => {
    const scene = sceneOf(layer(2), layer(3, { group: 9 }));

    assert.deepEqual(chosenLayers(scene, new Set([9])).map(({ id }) => id), [3]);
    assert.deepEqual([...stillThere(scene, new Set([2, 9, 77]))], [2, 9]);
  });
});

describe('boxes in a scene', () => {
  it('knows what the view shows', () => {
    assert.deepEqual(boxInView({ x: -200, y: 100, zoom: 2 }, { width: 400, height: 300 }), { left: 100, top: -50, right: 300, bottom: 100 });
  });

  it('goes round others, and between two corners in any order', () => {
    assert.equal(boxAround([]), null);
    assert.deepEqual(boxAround([{ left: 5, top: 5, right: 9, bottom: 9 }, { left: 0, top: 7, right: 6, bottom: 20 }]), { left: 0, top: 5, right: 9, bottom: 20 });
    assert.deepEqual(boxBetween({ x: 9.6, y: 1 }, { x: 2.2, y: 8 }), { left: 2, top: 1, right: 10, bottom: 8 });
  });
});

describe('the signs on the stage', () => {
  const scene = { ...sceneOf(), marks: [{ id: 3, name: 'Bridge', x: 500 }], notes: [{ id: 4, box: [1, 2, 3, 4], is_done: false }, { id: 5, box: [7, 8, 9, 9], is_done: true }] };

  it('names the screen, the zones and the open notes, and a done note only while it is chosen', () => {
    assert.deepEqual(signsOf(scene, { pulled: null, note: null }).map(({ id }) => id), ['frame', 3, 4]);
    assert.deepEqual(signsOf(scene, { pulled: null, note: 5 }).map(({ id }) => id), ['frame', 3, 4, 5]);
  });

  it('follows the hand that pulls one', () => {
    assert.equal(signsOf(scene, { pulled: { id: 3, x: 650 }, note: null })[1].x, 650);
    assert.deepEqual(frameShown(scene, { id: 'frame', x: 100, y: 5 }), { left: 100, top: 5, right: 484, bottom: 221 });
  });

  it('hangs zones from the top, and gives the front sign under the pointer', () => {
    const view = { x: 10, y: 300, zoom: 2 };
    const signs = signsOf(scene, { pulled: null, note: null }).map((sign) => placed(sign, view, () => 40));

    assert.equal(signs[1].top, 0);
    assert.equal(signAt(signs, { x: 1015, y: 5 }).id, 3);
    assert.equal(signAt(signs, { x: 14, y: 290 }).id, 4);
    assert.equal(signAt(signs, { x: 900, y: 900 }), null);
  });
});

describe('a picture of a scene in the editor', () => {
  it('knows its scene, and has something to send only after a stroke', () => {
    const doc = { version: 1, ofScene: linkToPart(1, 7) };
    assert.ok(showsPart(doc, 1, 7) && !showsPart(doc, 1, 8) && !showsPart({}, 1, 7));
    assert.equal(hasUnsentPart(doc), false);

    Object.assign(doc.ofScene, { base: {}, version: 1 });
    assert.equal(hasUnsentPart(doc), false);
    doc.version = 2;
    assert.equal(hasUnsentPart(doc), true);
  });
});
