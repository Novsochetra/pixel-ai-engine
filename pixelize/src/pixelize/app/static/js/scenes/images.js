import { pictureAddress } from './requests.js';

// The pictures of the scene that shows, loaded once each. A changed picture shows its old look until the new one is
// there, so nothing blinks.

const loaded = new Map();
const loading = new Set();
const shownLook = new Map();
let probe = null;

const keyOf = (scene, picture) => `${scene.number}:${picture.id}`;

async function load(scene, picture, onReady) {
  loading.add(picture.look);
  try {
    const blob = await fetch(pictureAddress(scene, picture)).then((reply) => (reply.ok ? reply.blob() : Promise.reject(new Error('gone'))));
    loaded.set(picture.look, await createImageBitmap(blob));
    onReady();
  } catch {
    // Painted over before it came: the news of the scene brings the next look.
  } finally {
    loading.delete(picture.look);
  }
}

export function imageOf(scene, picture, onReady = () => {}) {
  const key = keyOf(scene, picture);
  if (loaded.has(picture.look)) {
    shownLook.set(key, picture.look);

    return loaded.get(picture.look);
  }

  if (!loading.has(picture.look)) {
    load(scene, picture, onReady);
  }

  return loaded.get(shownLook.get(key)) ?? null;
}

export function forgetUnused(scene) {
  const used = new Set(scene.pictures.flatMap((picture) => [picture.look, shownLook.get(keyOf(scene, picture))]));
  for (const [look, image] of loaded) {
    if (!used.has(look)) {
      image.close();
      loaded.delete(look);
    }
  }
}

export const isDrawnAt = (scene) => (picture, x, y) => {
  const image = imageOf(scene, picture);
  if (!image) {
    return true;
  }

  probe ??= new OffscreenCanvas(1, 1).getContext('2d', { willReadFrequently: true });
  probe.clearRect(0, 0, 1, 1);
  probe.drawImage(image, x, y, 1, 1, 0, 0, 1, 1);

  return probe.getImageData(0, 0, 1, 1).data[3] > 0;
};
