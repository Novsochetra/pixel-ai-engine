import { answer } from '../api.js';
import { bufferFromUrl, pngUrl } from '../decode.js';
import { inTurn, letGo, noteSaved, postStroke, takeIn, takeWhole, untilHandIsUp } from '../linked-doc.js';
import { copyBuffer } from '../pixels.js';
import { drawnSince, isSameSize } from '../tiles/touches.js';
import { showToast } from '../toast.js';
import { byNumber } from './facts.js';
import { hasUnsentPart } from './linked.js';
import { pictureAddress, takeScene } from './requests.js';

// Between a scene's picture in the editor and the scene: each stroke goes there, and what changed there comes back.

// More than this is sent as a whole picture, as a list of so many pixels would be longer than that.
const MOST_PIXELS = 40_000;

const sceneAt = (number) => fetch(`/api/scenes/one?scene=${number}`).then(answer);

async function takeNews(doc, scene) {
  const link = doc.ofScene;
  link.changed = scene.changed;
  const picture = byNumber(scene.pictures, link.picture);
  if (!picture) {
    letGo(doc, 'ofScene', 'its layer is gone from the scene.');

    return;
  }

  if (picture.look === link.look) {
    return;
  }

  const next = await bufferFromUrl(pictureAddress(scene, picture));
  await untilHandIsUp();
  const isUnsent = hasUnsentPart(doc);
  if (link.base && isSameSize(link.base, next) && isSameSize(doc.pixels, next)) {
    takeIn(doc, link.base, next);
  } else {
    takeWhole(doc, next);
  }

  Object.assign(link, { look: picture.look, base: next, version: isUnsent ? null : doc.version });
  noteSaved(doc);
}

// Pixelized again or with a frame added, the picture has another size and goes as a whole.
function changeOf(link, now) {
  const pixels = isSameSize(link.base, now) ? drawnSince(link.base, now) : null;

  return pixels && pixels.length <= MOST_PIXELS ? { pixels } : { png: pngUrl(now).split(',')[1] };
}

async function send(doc) {
  const link = doc.ofScene;
  if (!hasUnsentPart(doc)) {
    return;
  }

  await untilHandIsUp();
  const [now, by] = [copyBuffer(doc.pixels), link.by];
  Object.assign(link, { version: doc.version, by: '' });
  const change = changeOf(link, now);
  if (change.pixels?.length === 0) {
    return;
  }

  const body = { scene: link.scene, by, edits: [{ do: 'paint', picture: link.picture, ...change }] };
  const scene = await postStroke(doc, link, { address: '/api/scenes/edit', by, body });
  link.base = now;
  takeScene(scene);
  // When this fails, the next news of the scene brings it.
  await takeNews(doc, scene).catch(() => {});
}

export const sendPart = (doc) => inTurn(doc, 'ofScene', () => send(doc)).catch((error) => showToast(error.message, 'error'));

// For an agent, that waits until its strokes are in the scene and reads a refusal itself.
export async function sendSceneFor(doc, agent) {
  if (doc.ofScene) {
    doc.ofScene.by = agent ?? '';
    await inTurn(doc, 'ofScene', () => send(doc));
  }
}

export const fetchPart = (doc) => inTurn(doc, 'ofScene', async () => takeNews(doc, await sceneAt(doc.ofScene.scene))).catch(() => {});
