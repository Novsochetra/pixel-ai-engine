import { byId, pointOn } from '../dom.js';
import { paintingFrom } from '../tiles/requests.js';
import { middlePoint, scenePoint } from './camera.js';
import { frameOf } from './facts.js';
import { model } from './model.js';
import { edit } from './requests.js';

// Pictures from the user's folders, dropped, chosen or pasted, become layers in front.

let takeChosen = null;

const nameOf = (file) => file.name.replace(/\.[^.]+$/, '') || 'Picture';

async function sizeOf(file) {
  const image = await createImageBitmap(file);
  const { width, height } = image;
  image.close();

  return { width, height };
}

const sent = async (file) => ({ ...(await paintingFrom(file)), name: nameOf(file) });

const isImage = ({ type }) => type.startsWith('image/');

// Many at once lie side by side, so none hides another.
export async function addFiles(files, { x, y } = middlePoint()) {
  const edits = [];
  let right = null;
  for (const file of [...files].filter(isImage)) {
    const { width, height } = await sizeOf(file);
    const left = right ?? Math.round(x - width / 2);
    edits.push({ do: 'add', ...(await sent(file)), places: [[left, Math.round(y - height / 2)]] });
    right = left + width;
  }

  if (edits.length) {
    await edit(edits, { selectMade: true });
  }
}

function choose(isMany, take) {
  takeChosen = take;
  const input = byId('scenes-file');
  input.multiple = isMany;
  input.click();
}

export const chooseToAdd = () => choose(true, (files) => addFiles(files));

export const chooseToSwap = () => choose(false, async ([file]) => edit([{ do: 'swap', layers: [...model.selected], ...(await sent(file)) }]));

// The hero stands at the foot of the game's screen. He is a guide: he shows sizes and never goes to the game.
export const chooseHero = () => choose(false, async ([file]) => {
  const { width, height } = await sizeOf(file);
  const { left, right, bottom } = frameOf(model.scene);
  await edit([{ do: 'add', ...(await sent(file)), guide: true, places: [[Math.round((left + right - width) / 2), bottom - height]] }], { selectMade: true });
});

function listenToDrops(stage) {
  stage.addEventListener('dragover', (event) => {
    if (event.dataTransfer.types.includes('Files')) {
      event.preventDefault();
      stage.dataset.dragging = 'true';
    }
  });
  stage.addEventListener('dragleave', () => (stage.dataset.dragging = 'false'));
  stage.addEventListener('drop', (event) => {
    event.preventDefault();
    stage.dataset.dragging = 'false';
    if (model.view) {
      addFiles(event.dataTransfer.files, scenePoint(pointOn(byId('scenes-canvas'), event)));
    }
  });
}

export function listenToAdding(isOpen) {
  byId('scenes-file').addEventListener('change', async ({ target }) => {
    const files = [...target.files].filter(isImage);
    target.value = '';
    if (files.length) {
      await takeChosen(files);
    }
  });
  listenToDrops(byId('scenes-stage'));
  window.addEventListener('paste', ({ clipboardData }) => isOpen() && addFiles(clipboardData.files));
}
