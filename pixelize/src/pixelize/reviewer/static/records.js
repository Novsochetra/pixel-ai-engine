import { activeDoc } from '/js/store.js';

// What each open picture's review is at. It goes with the picture: closing one forgets its review.
const records = new WeakMap();

const EMPTY = { what: '', isBusy: false, title: '', error: '', found: null, chosen: null, fixing: null, fixed: null, outcomes: {}, says: {}, since: 0 };

export const sizeOf = ({ pixels }) => (pixels ? `${pixels.width}x${pixels.height}` : '');

export function recordOf(doc) {
  const record = (doc && records.get(doc)) ?? EMPTY;
  // Pixelized again to another width, the picture no longer has those places.
  const isStale = record.found && record.found.size !== sizeOf(doc);

  return isStale ? { ...record, found: null, chosen: null } : record;
}

export function setRecord(doc, patch) {
  doc.isUsed = true;
  records.set(doc, { ...recordOf(doc), ...patch });
}

// A new review counts its places from 1 again, so nothing said about the last ones holds.
export function setFound(doc, found) {
  setRecord(doc, { found, chosen: null, isBusy: false, fixed: null, outcomes: {}, says: {}, error: '' });
}

export const activeRecord = () => recordOf(activeDoc());
