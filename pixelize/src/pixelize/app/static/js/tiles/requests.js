import { answer } from '../api.js';
import { el } from '../dom.js';
import { showToast } from '../toast.js';
import { chosenSet } from './model.js';

export const pictureAddress = (set, name) => `/api/tiles/picture?set=${set.number}&name=${name}&v=${set.drawn}`;

export const zipAddress = (set) => `/api/tiles/zip?set=${set.number}&v=${set.drawn}`;

function ask(action, body) {
  return fetch(`/api/tiles/${action}`, { method: 'POST', body: JSON.stringify(body) }).then(answer);
}

// What the user asks for from a button: a refusal shows, and the page stays as it is.
export async function askTiles(action, body) {
  try {
    return await ask(action, body);
  } catch (error) {
    showToast(error.message, 'error');

    return null;
  }
}

export const exportFiles = (set = chosenSet()) => el('a', { href: zipAddress(set), download: '' }).click();

export async function paintingFrom(file) {
  const bytes = new Uint8Array(await file.arrayBuffer());
  let text = '';
  for (let at = 0; at < bytes.length; at += 0x8000) {
    text += String.fromCharCode(...bytes.subarray(at, at + 0x8000));
  }

  return { source: file.name, png: btoa(text) };
}
