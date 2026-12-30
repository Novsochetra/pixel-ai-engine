import { touched } from '../changes.js';
import { openedBy } from '../claude/closing.js';
import { COMMANDS } from '../claude/commands.js';
import { withPixels } from '../claude/summary.js';
import { AS_IT_IS, openPicture } from '../documents.js';
import { byId, el } from '../dom.js';
import { answer } from '../api.js';
import { letGo, sendsSoon } from '../linked-doc.js';
import { copyBuffer } from '../pixels.js';
import { activeDoc, onChange, state, update } from '../store.js';
import { showToast } from '../toast.js';
import { byNumber, copiesOf } from './facts.js';
import { hasUnsentPart, linkToPart, showsPart } from './linked.js';
import { model, onScenesChange } from './model.js';
import { pictureAddress } from './requests.js';
import { fetchPart, sendPart } from './syncing.js';

// Pictures of a scene in the editor, where the user and agents mend their pixels while the scene shows them.

export const isEditingScene = () => state.docs.some(({ ofScene }) => ofScene);

async function openPart(scene, id, isBehind = false) {
  const open = state.docs.find((doc) => showsPart(doc, scene.number, id));
  const before = state.activeId;
  if (open) {
    update({ activeId: isBehind ? before : open.id });

    return open;
  }

  const picture = byNumber(scene.pictures, id);
  const blob = await (await fetch(pictureAddress(scene, picture))).blob();
  const doc = await openPicture(new File([blob], `${picture.name}.png`, { type: 'image/png' }), { ...state.settings, width: AS_IT_IS });
  doc.ofScene = { ...linkToPart(scene.number, id), look: picture.look, changed: scene.changed, base: copyBuffer(doc.pixels) };
  touched(doc);
  doc.ofScene.version = doc.version;
  update({ activeId: isBehind && before ? before : doc.id });

  return doc;
}

export async function openPicked(layer) {
  try {
    await openPart(model.scene, layer.picture);
    location.hash = '';
    update({ tool: 'pencil', mode: 'pixel' });
  } catch (error) {
    showToast(error.message, 'error');
  }
}

// For an agent. It opens behind what the user looks at.
async function openForAgent({ scene: number, part, agent }) {
  const alreadyOpen = state.docs.some((doc) => showsPart(doc, number, part));
  const doc = await openPart(await fetch(`/api/scenes/one?scene=${number}`).then(answer), part, true);
  if (!alreadyOpen) {
    doc.opened = openedBy(doc, agent);
  }

  return withPixels(doc);
}

function follow() {
  for (const doc of state.docs.filter(({ ofScene }) => ofScene)) {
    const scene = model.list.find(({ number }) => number === doc.ofScene.scene);
    if (!scene && model.isLoaded) {
      letGo(doc, 'ofScene', 'its scene is gone.');
    } else if (scene && scene.changed > doc.ofScene.changed) {
      doc.ofScene.changed = scene.changed;
      fetchPart(doc);
    }
  }
}

const parts = {};

function goToScene() {
  location.hash = `#scenes/${activeDoc().ofScene.scene}`;
}

function buildBar() {
  parts.text = el('span', { class: 'polish-bar__text', role: 'status' });
  parts.back = el('button', { class: 'secondary-button', type: 'button', title: 'Back to the scene', onClick: goToScene }, 'Back to the scene');
  parts.bar = el('div', { class: 'polish-bar', role: 'group', 'aria-label': 'Scene', hidden: true }, parts.text, parts.back);
  byId('stage').append(parts.bar);
}

function wordsOf(doc) {
  if (hasUnsentPart(doc)) {
    return 'Saving…';
  }

  const { scene, picture } = doc.ofScene;
  const copies = model.scene?.number === scene ? copiesOf(model.scene, picture) : 1;

  return copies > 1 ? `What you draw shows on ${copies} layers of the scene` : 'What you draw shows in the scene';
}

function renderBar() {
  const doc = activeDoc();
  parts.bar.hidden = !doc?.ofScene;
  if (doc?.ofScene) {
    parts.text.textContent = wordsOf(doc);
  }
}

export function followScenePictures() {
  COMMANDS.scene = openForAgent;
  buildBar();
  onChange(sendsSoon(hasUnsentPart, sendPart));
  onChange(renderBar);
  // A tab kept from before a reload can come back later than the first news of its scene.
  onChange(() => state.docs.some(({ ofScene }) => ofScene && !ofScene.changed) && follow());
  onScenesChange(follow);
}
