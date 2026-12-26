// The browser's own database on this computer. A picture's record is big, so windows have their own.

const NAME = 'pixelize';
const DOCS = 'docs';
const WINDOWS = 'windows';

const done = (request) => new Promise((resolve, reject) => {
  request.onsuccess = () => resolve(request.result);
  request.onerror = () => reject(request.error);
});

export function openStorage() {
  const request = indexedDB.open(NAME, 1);
  request.onupgradeneeded = () => {
    request.result.createObjectStore(DOCS, { keyPath: 'key' }).createIndex('window', 'window');
    request.result.createObjectStore(WINDOWS, { keyPath: 'id' });
  };

  return done(request);
}

const read = (database, name) => database.transaction(name).objectStore(name);

export const windowsIn = (database) => done(read(database, WINDOWS).getAll());

export const docsIn = (database, windowId) => done(read(database, DOCS).index('window').getAll(windowId));

// All of it is written or nothing, so a full disk leaves what was kept before.
export function write(database, { windowId, windowRecord, records, goneKeys }) {
  const transaction = database.transaction([DOCS, WINDOWS], 'readwrite');
  const docs = transaction.objectStore(DOCS);
  const windows = transaction.objectStore(WINDOWS);
  if (windowRecord) {
    windows.put(windowRecord);
  } else {
    windows.delete(windowId);
  }

  records.forEach((record) => docs.put(record));
  goneKeys.forEach((key) => docs.delete(key));

  return new Promise((resolve, reject) => {
    transaction.oncomplete = resolve;
    transaction.onerror = () => reject(transaction.error);
    transaction.onabort = () => reject(transaction.error);
  });
}

export async function forgetWindow(database, windowId) {
  const keys = await done(read(database, DOCS).index('window').getAllKeys(windowId));
  const transaction = database.transaction([DOCS, WINDOWS], 'readwrite');
  keys.forEach((key) => transaction.objectStore(DOCS).delete(key));
  transaction.objectStore(WINDOWS).delete(windowId);
}
