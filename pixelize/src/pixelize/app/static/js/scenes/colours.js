import { askSets, isOwnSet, ownSets, refreshSets } from '../colour-sets.js';
import { byId, el } from '../dom.js';
import { state } from '../store.js';
import { showToast } from '../toast.js';
import { chosenLayers, isLocked } from './facts.js';
import { choice, field, openForm } from './dialog.js';
import { model } from './model.js';
import { edit } from './requests.js';

// Colour sets: made from this scene, and put on its pictures, so a whole zone shares its colours.

const MOST_FREE = '32';

export const paletteChoice = (first) => choice('Colours from', 'palette', [...first, ...ownSets(state.options).map(({ value, label }) => [value, label])], first[0]?.[0]);

export const freeField = () => field('More colours a picture may add', { type: 'number', name: 'free', value: '0', min: '0', max: MOST_FREE, title: 'For what the set has nothing like, such as the greens of a plant in a set of stone' });

const tellRefusal = (error) => showToast(error.message, 'error');

const swatches = ({ colours }) => el('span', { class: 'colour-set__row' }, ...colours.map((colour) => el('i', { style: `background: ${colour}` })));

async function remove(name) {
  if (window.confirm(`Remove the colour set ${name}? Art made with it stays as it is.`)) {
    byId('scenes-dialog').close();
    await askSets('remove', { name }).catch(tellRefusal);
  }
}

const setRow = (set) => el('li', { class: 'colour-set' },
  el('span', {}, set.label), swatches(set),
  el('button', { class: 'text-button', type: 'button', 'aria-label': `Remove ${set.value}`, onClick: () => remove(set.value) }, 'Remove'));

async function make(form) {
  const name = form.get('name').trim();
  const isThere = isOwnSet(state.options, name);
  if (isThere && !window.confirm(`Replace the colour set ${name}?`)) {
    return;
  }

  try {
    const made = await askSets('new', { name, scene: model.scene.number, colours: Number(form.get('colours')), replace: isThere });
    showToast(`Made ${made.label}. Use it when you make pixel art or tiles.`);
  } catch (error) {
    tellRefusal(error);
  }
}

export async function openSets() {
  await refreshSets().catch(() => {});
  const sets = ownSets(state.options);
  openForm({
    title: 'Colour sets',
    words: `This scene uses ${model.scene.colours} colours in all. Make a set from it, and new art keeps the same colours.`,
    fields: [
      sets.length ? el('ul', { class: 'colour-sets' }, ...sets.map(setRow)) : null,
      field('Name', { type: 'text', name: 'name', value: model.scene.name.slice(0, 40), required: true, maxlength: '40' }),
      field('Most colours', { type: 'number', name: 'colours', value: '64', min: '2', max: '256', required: true }),
    ],
    go: 'Make set',
    onGo: make,
  });
}

// The chosen layers, or all that are free to change and go to the game.
function layersToRecolour() {
  const chosen = chosenLayers(model.scene, model.selected);

  return (chosen.length ? chosen : model.scene.layers.filter(({ is_guide: isGuide }) => !isGuide)).filter((layer) => !isLocked(model.scene, layer));
}

export async function openRecolour() {
  await refreshSets().catch(() => {});
  const layers = layersToRecolour().map(({ id }) => id);
  if (!ownSets(state.options).length || !layers.length) {
    showToast(layers.length ? 'Make a colour set first: More, Colour sets.' : 'All layers are locked.', 'error');

    return;
  }

  openForm({
    title: 'Put on a colour set',
    words: `${layers.length} ${layers.length === 1 ? 'layer takes' : 'layers take'} the nearest colours of the set. No pixel moves, and Undo brings the old colours back.`,
    fields: [paletteChoice([]), freeField()],
    go: 'Change colours',
    onGo: (form) => edit([{ do: 'recolour', layers, palette: form.get('palette'), free: Number(form.get('free')) }]),
  });
}
