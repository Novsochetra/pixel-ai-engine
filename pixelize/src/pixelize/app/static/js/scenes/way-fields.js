import { el } from '../dom.js';
import { edit } from './requests.js';

// How the chosen layers go by when the game's screen moves.

const SPEEDS = 'Ground 1, middle 0.5, far trees 0.13, sky 0.03, plants in front 1.2';

const idsOf = (layers) => layers.map(({ id }) => id);

// The value they share, or nothing.
const shared = (layers, name) => (layers.every((layer) => layer[name] === layers[0][name]) ? String(layers[0][name]) : '');

const numberField = (layers, { name, title, words, ...more }) => el('label', { class: 'inline-field', title: words }, title,
  el('input', { class: 'number-field', type: 'number', value: shared(layers, name), min: '0', ...more,
    onChange: ({ target }) => target.value !== '' && edit([{ do: 'set', layers: idsOf(layers), [name]: Number(target.value) }]) }));

export function wayFields(layers) {
  const isRepeated = layers.every(({ is_repeated: isOn }) => isOn);
  const isApart = layers.some(({ speed, is_repeated: isOn }) => speed !== 1 || isOn);

  return el('div', { class: 'scenes__place scenes__way' },
    numberField(layers, { name: 'speed', title: 'Speed', words: `How fast it goes by in the scroll view and the game. ${SPEEDS}`, max: '4', step: 'any' }),
    isApart ? numberField(layers, { name: 'start', title: 'From x', words: 'Where the screen is when the layer lies just as here: where its zone begins. It shows until the next start', step: '1' }) : null,
    el('label', { class: 'scenes__check', title: 'The picture goes on to the left and right, so you lay a far strip only once' },
      el('input', { type: 'checkbox', checked: isRepeated, onChange: () => edit([{ do: 'set', layers: idsOf(layers), repeated: !isRepeated }]) }), 'Repeat sideways'));
}
