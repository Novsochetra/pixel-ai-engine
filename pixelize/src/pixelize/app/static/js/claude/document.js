import { state } from '../store.js';

export function docOf({ picture }) {
  const doc = state.docs.find(({ id, pixels }) => id === picture && pixels);
  if (!doc) {
    throw new Error(`No open picture has the number ${picture}. List the pictures to see their numbers.`);
  }

  return doc;
}

export function checkVersion(doc, { expectedVersion }) {
  if (state.isDrawing) {
    throw new Error('The artist is drawing. Look again after the stroke.');
  }

  if (expectedVersion !== undefined && expectedVersion !== doc.version) {
    throw new Error(`Picture changed (current version ${doc.version}). Look again before editing.`);
  }
}
