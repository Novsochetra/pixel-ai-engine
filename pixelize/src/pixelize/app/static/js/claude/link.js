import { isFront, page, takeFront } from '../front.js';
import { listenToBlanks } from './blank.js';
import { runCommand } from './commands.js';
import { windowInfo } from './window-info.js';

const RETRY_AFTER = 2000;
const address = (action) => `/api/claude/${action}?page=${page}`;

async function post(action, body = {}) {
  const reply = await fetch(address(action), { method: 'POST', body: JSON.stringify(['claim', 'next'].includes(action) ? { info: windowInfo() } : body) });
  // A server with a password has no tools for Claude, so there is nothing to wait for.
  if (reply.status === 404) {
    return { off: true };
  }

  if (!reply.ok) {
    throw new Error(`The server answered ${reply.status}.`);
  }

  return reply.json();
}

async function carryOut(command) {
  const answer = await runCommand(command).catch((error) => ({ error: error.message }));
  await post('answer', { ...answer, number: command.number });
}

const pause = () => new Promise((resolve) => setTimeout(resolve, RETRY_AFTER));

// The server holds each request until an agent sends a command, so the page answers at once and asks
// again only every 25 seconds. A stopped server is asked again until it is back.
async function waitForCommands() {
  let wasStopped = false;
  for (;;) {
    try {
      // A new server knows no window yet, and the commands belong to the one used last, not to the
      // one that asks first.
      if (wasStopped && isFront()) {
        await post('claim');
      }

      wasStopped = false;
      const { command, off } = await post('next');
      if (off) {
        return;
      }

      if (command) {
        await carryOut(command);
      }
    } catch {
      wasStopped = true;
      await pause();
    }
  }
}

export function listenToClaude() {
  listenToBlanks();
  const claim = () => {
    takeFront();

    return post('claim').catch(() => {});
  };

  window.addEventListener('focus', claim);
  // Back in the browser can bring this page back after it left.
  window.addEventListener('pageshow', claim);
  window.addEventListener('pagehide', () => navigator.sendBeacon(address('leave')));
  claim().then(waitForCommands);
}
