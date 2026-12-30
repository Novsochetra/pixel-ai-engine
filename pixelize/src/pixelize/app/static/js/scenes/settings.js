import { coloursAsked, ownSets, refreshSets } from '../colour-sets.js';
import { state } from '../store.js';
import { freeField, paletteChoice } from './colours.js';
import { choice, field, openForm, pair } from '../dialog.js';
import { model, scenesChanged } from './model.js';
import { askScenes, edit, loadScene } from './requests.js';

// The name, the folder and the sizes of a scene, for a new one and for one that is there.

const START = { name: '', folder: '', width: 3840, height: 216, frame_width: 384, frame_height: 216 };
const NUMBERS = ['width', 'height', 'frame_width', 'frame_height'];

const number = (title, name, value) => field(title, { type: 'number', name, value: String(value), min: '1', required: true, inputmode: 'numeric' });

function fieldsOf(scene) {
  return [
    field('Name', { type: 'text', name: 'name', value: scene.name, required: true, maxlength: '80', placeholder: 'Mission 1' }),
    field('Folder', { type: 'text', name: 'folder', value: scene.folder, maxlength: '80', placeholder: 'My game' }),
    pair(number('Width', 'width', scene.width), number('Height', 'height', scene.height)),
    pair(number('Game screen, width', 'frame_width', scene.frame_width), number('Height', 'frame_height', scene.frame_height)),
  ];
}

const givenBy = (form) => Object.fromEntries([...form].map(([name, value]) => [name, NUMBERS.includes(name) ? Number(value) : value]));

export function showScene(number) {
  if (number === model.scene?.number) {
    return;
  }

  scenesChanged({ chosen: number, scene: null, view: null, selected: new Set(), drag: null, draft: null, note: null, pulled: null, scroll: null });
  loadScene(number).catch(() => {});
}

export function openNewScene() {
  const folder = model.scene?.folder ?? '';
  openForm({
    title: 'New scene',
    words: 'One zone, or a whole mission in one wide canvas. You can change all of this later.',
    fields: fieldsOf({ ...START, folder }),
    go: 'Make scene',
    async onGo(form) {
      const scene = await askScenes('new', givenBy(form));
      if (scene) {
        showScene(scene.number);
      }
    },
  });
}

export const openSettings = () => openForm({
  title: 'Name and size',
  fields: fieldsOf(model.scene),
  go: 'Save',
  onGo: (form) => edit([{ do: 'canvas', ...givenBy(form) }]),
});

// A painting has thousands of colours and no pixels of its own, so its size is the user's to say.
export async function openMakePixelArt(picture) {
  await refreshSets().catch(() => {});
  openForm({
    title: 'Make pixel art',
    words: `${picture.name} is ${picture.width} × ${picture.height}. Give the size it has in the game.`,
    fields: [
      field('Width in the game, in pixels', { type: 'number', name: 'width', value: String(Math.min(picture.width, 128)), min: '1', max: '2048', required: true }),
      field('Most colours, when its own', { type: 'number', name: 'colours', value: '32', min: '2', max: '256', required: true }),
      ...(ownSets(state.options).length ? [paletteChoice([['none', 'Its own']]), freeField()] : []),
      choice('Background', 'background', [['clear', 'Take it out'], ['keep', 'Keep it']], 'keep'),
    ],
    go: 'Make pixel art',
    onGo: (form) => edit([{ do: 'pixelize', picture: picture.id, width: Number(form.get('width')), colours: Number(form.get('colours')), ...coloursAsked({ palette: form.get('palette') ?? 'none', free: form.get('free') }), clear_background: form.get('background') === 'clear' }]),
  });
}

export async function removeScene() {
  const { number, name } = model.scene;
  if (!window.confirm(`Remove ${name}? It cannot come back.`)) {
    return;
  }

  if (await askScenes('remove', { scene: number })) {
    scenesChanged({ chosen: null, scene: null });
  }
}
