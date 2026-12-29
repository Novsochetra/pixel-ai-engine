// Which window was used last: Claude's commands go there, and only that one keeps lines open to the server.

const LAST_USED = 'pixelize-last-used';

export const page = crypto.randomUUID();

export const isFront = () => localStorage.getItem(LAST_USED) === page;

export const takeFront = () => localStorage.setItem(LAST_USED, page);

let lines = new AbortController();

// For a held request: it ends as soon as another window is used, so that one has a line free.
export const frontSignal = () => lines.signal;

// The browser tells only the other windows of a change.
globalThis.addEventListener?.('storage', ({ key }) => {
  if (key === LAST_USED && !isFront()) {
    lines.abort();
    lines = new AbortController();
  }
});
