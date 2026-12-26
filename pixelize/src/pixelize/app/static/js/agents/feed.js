const RETRY_AFTER = 2000;

const pause = () => new Promise((resolve) => setTimeout(resolve, RETRY_AFTER));

function untilVisible() {
  if (!document.hidden) {
    return Promise.resolve();
  }

  return new Promise((resolve) => document.addEventListener('visibilitychange', resolve, { once: true }));
}

// The server holds each request until an agent reports, so the page shows it at once and still asks
// only every 25 seconds. A window nobody sees stops asking: a browser allows few requests at a time.
export async function followAgents(onAgents, onOff) {
  let seen = 0;
  for (;;) {
    await untilVisible();
    try {
      const reply = await fetch(`/api/agents?seen=${seen}`);
      // A server with a password has no Agents page.
      if (reply.status === 404) {
        onOff();

        return;
      }

      const { version, agents } = await reply.json();
      seen = version;
      onAgents(agents);
    } catch {
      await pause();
    }
  }
}
