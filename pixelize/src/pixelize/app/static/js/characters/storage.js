import { character, label } from './model.js';

export const actors = [];
let db;
let opening;
const dirty = new Set();
export const notify = (message) => { document.getElementById('ch-status').textContent = message; };

export function ready() {
  opening ??= new Promise((resolve, reject) => {
    const request = indexedDB.open('pixelize-characters', 1);
    request.onupgradeneeded = () => request.result.createObjectStore('actors', { keyPath: 'id' }).createIndex('name', 'name', { unique: true });
    request.onerror = () => reject(request.error);
    request.onsuccess = () => {
      db = request.result;
      const read = db.transaction('actors').objectStore('actors').getAll();
      read.onerror = () => reject(read.error);
      read.onsuccess = () => {
        actors.push(...read.result);
        resolve();
      };
    };
  });
  return opening;
}

export function create(options) {
  if (actors.some((a) => a.name === label(options.character))) throw new Error('Choose another character name.');
  const actor = character(options);
  actors.push(actor);
  return actor;
}

// A second editor window must never silently replace a newer copy.
export function persist(actor) {
  if (dirty.has(actor)) return;
  dirty.add(actor);
  queueMicrotask(() => {
    dirty.delete(actor);
    const transaction = db.transaction('actors', 'readwrite');
    const store = transaction.objectStore('actors');
    const read = store.get(actor.id);
    const revision = actor.revision++;
    const copy = structuredClone(actor);
    read.onsuccess = () => {
      if ((read.result?.revision ?? 0) !== revision) transaction.abort();
      else store.put(copy);
    };
    transaction.onabort = () => {
      actor.conflict = true;
      notify('Save failed. Check storage or another window. Export your changes before reloading.');
    };
    transaction.oncomplete = () => {
      if (!actor.conflict) notify('Saved in this browser');
    };
  });
}
