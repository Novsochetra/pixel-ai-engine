import { frontSignal, isFront } from '../front.js';

const RETRY_AFTER = 2000;
const REST = 15000;
const SHORT_REST = 2000;
const LOOK_AGAIN = 250;

const pause = (time) => new Promise((resolve) => setTimeout(resolve, time));

function untilVisible() {
  if (!document.hidden) {
    return Promise.resolve();
  }

  return new Promise((resolve) => document.addEventListener('visibilitychange', resolve, { once: true }));
}

const mayHold = (isLive) => isLive() && isFront();

async function rest(isLive) {
  for (let rested = 0; rested < (isLive() ? SHORT_REST : REST) && !mayHold(isLive); rested += LOOK_AGAIN) {
    await pause(LOOK_AGAIN);
  }
}

// The server holds each request until something changes, so the page shows it at once and still asks
// only every 25 seconds. A browser allows six requests at a time for all its windows together, so a window
// nobody sees stops asking, and a page that is not live, or a window beside the one in use, asks now and then,
// without being held.
export async function followServer(address, { onNews, onOff, isLive }) {
  let seen = 0;
  for (;;) {
    await untilVisible();
    const signal = frontSignal();
    try {
      const reply = await fetch(`${address}?seen=${mayHold(isLive) ? seen : 0}`, { signal });
      // A server with a password has no Agents page and no Tiles page.
      if (reply.status === 404) {
        onOff();

        return;
      }

      const news = await reply.json();
      seen = news.version;
      onNews(news);
      await rest(isLive);
    } catch {
      await (signal.aborted ? rest(isLive) : pause(RETRY_AFTER));
    }
  }
}
