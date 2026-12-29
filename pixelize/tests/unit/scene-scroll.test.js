import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { layerAt } from '../../src/pixelize/app/static/js/scenes/facts.js';
import { inReach, layOf, placesOf, walked } from '../../src/pixelize/app/static/js/scenes/scroll.js';
import { isNoteShown } from '../../src/pixelize/app/static/js/scenes/tags.js';

const layer = (more = {}) => ({ id: 1, picture: 1, x: 0, y: 0, group: null, is_hidden: false, is_locked: false, is_mirrored: false, speed: 1, start: 0, is_repeated: false, ...more });
const sceneOf = (...layers) => ({ layers, groups: [], pictures: [{ id: 1, width: 100, height: 20 }], width: 1000, frame_width: 384 });
const lefts = (scene, at, span, which = 0) => placesOf(scene.layers[which], 100, span, layOf(scene, at)).map(({ x }) => x);

describe('a scene as the game scrolls it', () => {
  it('keeps the ground in its place, and a far layer nearly on its spot of the screen', () => {
    const scene = sceneOf(layer({ x: 250 }), layer({ x: 50, speed: 0.13 }));

    assert.deepEqual(lefts(scene, 200, [200, 584]), [250]);
    assert.deepEqual(lefts(scene, 200, [200, 584], 1), [200 + 24]);
  });

  it('shows every layer where it lies when the screen is at its start', () => {
    const scene = sceneOf(layer({ x: 520, start: 500, speed: 0.3 }));

    assert.deepEqual(lefts(scene, 500, [500, 884]), [520]);
  });

  it('repeats a picture sideways over the screen, and in the still scene only inside it', () => {
    const scene = sceneOf(layer({ x: 30, speed: 0.5, is_repeated: true }));

    assert.deepEqual(lefts(scene, 100, [100, 484]), [80, 180, 280, 380, 480]);
    assert.deepEqual(lefts(scene, null, [-500, 5000]), [-70, 30, 130, 230, 330, 430, 530, 630, 730, 830, 930]);
    assert.deepEqual(placesOf(scene.layers[0], 100, [-500, 5000], layOf(scene))[0].span, [0, 1000]);
  });

  it('gives each zone its own sky: one shows until the start of the next', () => {
    const scene = sceneOf(layer({ speed: 0.03, is_repeated: true }), layer({ start: 600, x: 600, speed: 0.03, is_repeated: true }));

    assert.deepEqual([lefts(scene, 599, [599, 983]).length > 0, lefts(scene, 599, [599, 983], 1).length > 0], [true, false]);
    assert.deepEqual([lefts(scene, 600, [600, 984]).length > 0, lefts(scene, 600, [600, 984], 1).length > 0], [false, true]);
    assert.deepEqual(placesOf(scene.layers[0], 100, [0, 1000], layOf(scene))[0].span, [0, 600]);
  });

  it('takes hold of a repeated picture wherever it shows', () => {
    const scene = sceneOf(layer({ is_repeated: true }));
    const asked = [];
    const found = layerAt(scene, { x: 437.5, y: 3 }, (_, x, y) => asked.push([x, y]));

    assert.equal(found.id, 1);
    assert.deepEqual(asked, [[37, 3]]);
  });

  it('walks to the end and back, and never past an end', () => {
    const scene = sceneOf();

    assert.deepEqual(walked({ at: 610, way: 1 }, scene, 10), { at: 616, way: -1 });
    assert.deepEqual(walked({ at: 5, way: -1 }, scene, 10), { at: 0, way: 1 });
    assert.deepEqual([inReach(scene, -20), inReach(scene, 9000), inReach({ ...scene, width: 200 }, 50)], [0, 616, 0]);
  });

  it('shows a note of the scroll view only there', () => {
    assert.equal(isNoteShown({ id: 4, is_done: false, scroll: 0 }, null), false);
    assert.equal(isNoteShown({ id: 4, is_done: false, scroll: null }, null), true);
  });
});
