import { answer } from '/js/api.js';

// Asks Claude for a review or a turn of a fix. Any number can run at once: one request waits for the
// answers of all, as the browser opens only six to a server and the rest of the page needs some.
// `onPart` gets what Claude tells before the answer is whole.

const page = crypto.randomUUID();
const waiting = new Map();
let isListening = false;

async function post(action, query, options = {}) {
  const reply = await fetch(`/api/reviewer/${action}?${new URLSearchParams({ page, ...query })}`, { method: 'POST', body: '{}', ...options });
  if (reply.status === 404) {
    throw new Error('This page is newer than the Pixelize that runs. Stop Pixelize and start it again.');
  }

  return answer(reply);
}

function settle({ job, answer: given, error, part }) {
  const asked = waiting.get(job);
  if (part) {
    asked?.onPart(part);

    return;
  }

  waiting.delete(job);
  if (error) {
    asked?.reject(new Error(error));
  } else {
    asked?.resolve(given);
  }
}

async function listen() {
  isListening = true;
  try {
    while (waiting.size > 0) {
      const { done } = await post('jobs');
      done.forEach(settle);
    }
  } catch (error) {
    [...waiting.keys()].forEach((job) => settle({ job, error: error.message }));
  }

  isListening = false;
}

export function askClaude(what, { query, body, signal, onPart = () => {} }) {
  const job = crypto.randomUUID();

  return new Promise((resolve, reject) => {
    const fail = (error) => {
      waiting.delete(job);
      reject(error);
    };

    waiting.set(job, { resolve, reject, onPart });
    signal?.addEventListener('abort', () => fail(signal.reason));
    post('start', { ...query, do: what, job }, { body, signal }).catch(fail);
    if (!isListening) {
      listen();
    }
  });
}
