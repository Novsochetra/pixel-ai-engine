import { byId, el } from '../dom.js';
import { chosenLayers, copiesOf, isLocked, isPainting, pictureOf } from './facts.js';
import { act } from './acts.js';
import { model } from './model.js';
import { edit } from './requests.js';
import { openMakePixelArt } from './settings.js';
import { wayFields } from './way-fields.js';

// Under the list: the facts of the chosen layer, and what is needed only now and then.

let shownKey = '';

const placeField = (layer, name) => el('label', { class: 'inline-field' }, name.toUpperCase(),
  el('input', { class: 'number-field', type: 'number', value: String(layer[name]), 'aria-label': `${name.toUpperCase()} in the scene`, disabled: isLocked(model.scene, layer),
    onChange: ({ target }) => target.value !== '' && edit([{ do: 'set', layers: [layer.id], [name]: Math.round(Number(target.value)) }]) }));

const button = (title, words, onClick) => el('button', { class: 'secondary-button', type: 'button', title: words, onClick }, title);

function guideField(layers) {
  const isGuide = layers.every(({ is_guide: isOn }) => isOn);

  return el('label', { class: 'scenes__check', title: 'To check sizes, such as the hero. It never goes to the game' },
    el('input', { type: 'checkbox', checked: isGuide, onChange: () => edit([{ do: 'set', layers: layers.map(({ id }) => id), guide: !isGuide }]) }), 'Only a guide');
}

function partsOfOne(layer) {
  const picture = pictureOf(model.scene, layer);
  const copies = copiesOf(model.scene, picture.id);
  const colours = isPainting(picture) ? 'over 256 colours' : `${picture.colours} colours`;

  return [
    el('div', { class: 'scenes__place' }, placeField(layer, 'x'), placeField(layer, 'y')),
    el('p', { class: 'note' }, `${picture.width} × ${picture.height}, ${colours}${picture.source ? `, from ${picture.source.split('/').at(-1)}` : ''}`),
    isPainting(picture) ? el('div', {}, el('p', { class: 'note' }, 'This is a painting, not pixel art yet.'), button('Make pixel art…', 'Puts it on real pixels with few colours', () => openMakePixelArt(picture))) : null,
    copies > 1 ? el('div', {}, el('p', { class: 'note' }, `${copies} layers show this picture. A pixel you change shows on all of them.`),
      button('Give this one its own picture', 'Then you can change it without the others', () => act('separate'))) : null,
  ];
}

export function renderInspector() {
  const layers = chosenLayers(model.scene, model.selected);
  const looks = layers.map((layer) => [layer, pictureOf(model.scene, layer), layers.length === 1 && copiesOf(model.scene, layer.picture)]);
  const key = JSON.stringify([model.scene.number, looks]);
  if (key === shownKey) {
    return;
  }

  shownKey = key;
  const part = byId('scenes-chosen');
  part.hidden = layers.length === 0;
  const title = layers.length === 1 ? layers[0].name : `${layers.length} layers`;
  part.replaceChildren(...(layers.length ? [el('strong', { class: 'tile-part__title' }, title), ...(layers.length === 1 ? partsOfOne(layers[0]) : []), wayFields(layers), guideField(layers)].filter(Boolean) : []));
}
