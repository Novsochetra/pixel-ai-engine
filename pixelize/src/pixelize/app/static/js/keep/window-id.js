// Two open windows must not write over each other's work, so each holds a lock on its own name for
// as long as it is open.

const OWN = 'pixelize-window';
const RELOAD_WAIT = 1000;

export function hold(windowId, options) {
  return new Promise((resolve) => {
    navigator.locks.request(`${OWN}-${windowId}`, options, (lock) => {
      resolve(Boolean(lock));

      return lock ? new Promise(() => {}) : null;
    }).catch(() => resolve(false));
  });
}

// A reload can come before the old page let go. A tab that was duplicated has the name of the first
// one, which never lets go, so the wait ends.
const holdOwn = (windowId) => hold(windowId, { signal: AbortSignal.timeout(RELOAD_WAIT) });

async function firstFree(windowIds) {
  for (const windowId of windowIds) {
    if (await hold(windowId, { ifAvailable: true })) {
      return windowId;
    }
  }

  return null;
}

// The name this tab had before a reload; else that of a window that was closed; else a new one.
// A window with nothing kept has no name worth going back to.
export async function takeWindowId(known, waiting) {
  const own = known.find((windowId) => windowId === sessionStorage.getItem(OWN));
  if (own && (await holdOwn(own))) {
    return own;
  }

  const windowId = (own ? null : await firstFree(waiting)) ?? crypto.randomUUID();
  await hold(windowId, { ifAvailable: true });
  sessionStorage.setItem(OWN, windowId);

  return windowId;
}
