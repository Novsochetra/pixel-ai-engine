import { answer } from '../api.js';
import { el } from '../dom.js';
import { showToast } from '../toast.js';
import { stillThere } from './facts.js';
import { model, scenesChanged } from './model.js';

export const pictureAddress = (scene, { look }) => `/api/scenes/picture?scene=${scene.number}&look=${look}`;

const ask = (action, body) => fetch(`/api/scenes/${action}`, { method: 'POST', body: JSON.stringify(body) }).then(answer);

// An answer can come after newer news of the same scene, and then says nothing new.
export function takeScene(scene, patch = {}) {
  if (scene.number !== model.chosen) {
    return;
  }

  const isOld = model.scene?.number === scene.number && model.scene.changed > scene.changed;
  const now = isOld ? model.scene : scene;
  scenesChanged({ scene: now, selected: stillThere(now, patch.selected ?? model.selected), ...(patch.drag === null && { drag: null }) });
}

export async function loadScene(number) {
  const scene = await fetch(`/api/scenes/one?scene=${number}`).then(answer);
  takeScene(scene);
}

// A refusal shows, and the page stays as it is.
export async function askScenes(action, body) {
  try {
    return await ask(action, body);
  } catch (error) {
    showToast(error.message, 'error');

    return null;
  }
}

let waiting = Promise.resolve();
const before = new Set();

// Arrow keys gather many small moves; they go out before any other change.
export const beforeEdits = (send) => before.add(send);

export function edit(edits, { selectMade = false, body = {} } = {}) {
  before.forEach((send) => send());

  return send(edits, { selectMade, body });
}

// One after the other, so each change stands on the one before.
export function send(edits, { selectMade = false, body = {} } = {}) {
  const scene = model.chosen;
  waiting = waiting.then(async () => {
    const told = await askScenes('edit', { scene, edits, ...body });
    if (told) {
      takeScene(told, { drag: null, ...(selectMade && { selected: new Set(told.made) }) });
    } else {
      scenesChanged({ drag: null });
    }

    return told;
  });

  return waiting;
}

export async function step(move, whose = '') {
  before.forEach((send) => send());
  await waiting;
  const told = await askScenes(move, { scene: model.chosen, of: whose });
  if (told) {
    takeScene(told);
    if (!told.did_change) {
      showToast('Others changed the same things since, so nothing went back.');
    }
  }
}

export const exportFiles = () => el('a', { href: `/api/scenes/zip?scene=${model.chosen}`, download: '' }).click();
