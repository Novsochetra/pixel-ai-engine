import assert from 'node:assert/strict';
import { before, describe, it } from 'node:test';

const TEXT = { tagName: 'INPUT', type: 'text' };
const COLOUR = { tagName: 'INPUT', type: 'color' };

// ⌘Z in a text field took back the last stroke on the art instead of the last word.
describe('keys in a text field', () => {
  const ran = [];
  let press;

  before(async () => {
    const element = { getContext: () => ({}), addEventListener: () => {}, dataset: {} };
    globalThis.document = { getElementById: () => element, querySelector: () => null };
    globalThis.window = { addEventListener: (kind, listener) => kind === 'keydown' && (press = listener) };
    globalThis.matchMedia = () => ({ matches: false, addEventListener: () => {} });
    const { listenToKeys } = await import('../../src/pixelize/app/static/js/shortcuts.js');
    listenToKeys({ undo: () => ran.push('undo'), pixelize: () => ran.push('pixelize'), tool: (tool) => ran.push(tool) });
  });

  const key = (target, name, metaKey) => press({ key: name, metaKey, ctrlKey: false, shiftKey: false, target, preventDefault: () => ran.push('stopped') });

  it('stay with the text', () => {
    key(TEXT, 'z', true);
    key(TEXT, 'Enter', true);
    key(TEXT, 'b', false);
    key(TEXT, ' ', false);

    assert.deepEqual(ran, []);
  });

  it('still work from a colour field', () => {
    key(COLOUR, 'z', true);

    assert.deepEqual(ran, ['stopped', 'undo']);
  });
});
