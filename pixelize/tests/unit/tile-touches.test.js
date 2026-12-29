import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { createHistory } from '../../src/pixelize/app/static/js/history.js';
import { docOf, recordOf, signatureOf } from '../../src/pixelize/app/static/js/keep/records.js';
import { byHandWords, hasUnsent, linkTo, picturesToPolish, titleOf } from '../../src/pixelize/app/static/js/tiles/linked.js';
import { drawnSince, merged, reviseWith } from '../../src/pixelize/app/static/js/tiles/touches.js';

// One letter a pixel, so a row of pixels reads as a word.
const COLOURS = { '.': [0, 0, 0, 0], g: [0, 128, 0, 255], r: [255, 0, 0, 255], b: [0, 0, 255, 255] };

const row = (letters) => ({ width: letters.length, height: 1, data: new Uint8ClampedArray([...letters].flatMap((letter) => COLOURS[letter])) });

const lettersOf = ({ data }) =>
  Array.from({ length: data.length / 4 }, (_, i) => Object.keys(COLOURS).find((letter) => COLOURS[letter].join() === data.slice(i * 4, i * 4 + 4).join())).join('');

describe('a tile picture that two change at once', () => {
  it('sends only what was drawn, and clear for what was erased', () => {
    assert.deepEqual(drawnSince(row('ggg.'), row('gr..')), [[1, 0, '#ff0000'], [2, 0, 'clear']]);
    assert.deepEqual(drawnSince(row('gg'), row('gg')), []);
  });

  it('keeps a stroke not sent yet on the newer picture', () => {
    assert.equal(lettersOf(merged({ base: row('gggg'), now: row('grgg'), next: row('gggb') })), 'grgb');
  });

  it('undoes only what was drawn here, not what the other drew since', () => {
    const history = createHistory();
    history.record(row('gggg'));
    history.revise(reviseWith(row('grgg'), row('grgb')));

    assert.equal(lettersOf(history.undo(row('grgb'))), 'gggb');
    assert.equal(lettersOf(history.redo(row('gggb'))), 'grgb');
  });

  it('leaves a step of another size as it is', () => {
    const history = createHistory();
    history.record(row('gg'));
    history.revise(reviseWith(row('gggg'), row('bbbb')));

    assert.equal(lettersOf(history.undo(row('bbbb'))), 'gg');
  });
});

describe('the link between a tab and its tile set', () => {
  const doc = { id: 1, name: 'Bank', file: null, pixels: row('gg'), info: null, history: createHistory(), version: 3 };

  it('is kept, and asks for the newest picture when it comes back', () => {
    const linked = { ...doc, ofSet: { ...linkTo(7, 'room'), base: row('gg'), version: 3 } };
    const back = docOf(structuredClone(recordOf('window', linked)), null);

    assert.deepEqual(back.ofSet, linkTo(7, 'room'));
    assert.notEqual(signatureOf(linked), signatureOf(doc));
    assert.equal(docOf(structuredClone(recordOf('window', doc)), null).ofSet, null);
  });

  it('knows a stroke that is not on the tiles yet', () => {
    const ofSet = { ...linkTo(7, 'room'), base: row('gg'), version: 3 };

    assert.equal(hasUnsent({ version: 3, ofSet }), false);
    assert.equal(hasUnsent({ version: 4, ofSet }), true);
    assert.equal(hasUnsent({ version: 4, ofSet: linkTo(7, 'room') }), false);
    assert.equal(hasUnsent({ version: 4, ofSet: null }), false);
  });

  it('offers the room first and only the pictures the set has', () => {
    const set = { made: ['kit', 'mat', 'bareblock'] };

    assert.deepEqual(picturesToPolish(set), ['room', 'kit', 'mat', 'pixels']);
    assert.equal(titleOf(set, 'kit'), 'Tiles');
    assert.equal(titleOf({ made: ['kit', 'cover'] }, 'kit'), 'Tiles with grass');
  });

  it('says what was changed by hand, and what no longer fits', () => {
    assert.equal(byHandWords({ polished: 0, unfit: 0 }), '');
    assert.equal(byHandWords({ polished: 1200, unfit: 3 }), '1,200 changed by hand, 3 no longer fit');
  });
});
