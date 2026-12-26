// What the Agents page says about each agent, worked out from what the server lists.

const SECOND = 1000;
const MINUTE = 60 * SECOND;
const HOUR = 60 * MINUTE;
// The slowest pictures take about a minute to pixelize, so a working agent is not called quiet sooner.
const QUIET_AFTER = 2 * MINUTE;
const EARLIER_AFTER = 10 * MINUTE;

export const STATE_NAMES = { working: 'Working', quiet: 'Quiet', waiting: 'Waiting', done: 'Done', stuck: 'Stuck' };

export const currentArt = (agent) => agent.arts.at(-1);

export function shownState(art, now) {
  return art.state === 'working' && now - art.changed > QUIET_AFTER ? 'quiet' : art.state;
}

export function ageText(changed, now) {
  const age = Math.max(0, now - changed);
  if (age < 5 * SECOND) {
    return 'just now';
  }

  if (age < MINUTE) {
    return `${Math.floor(age / SECOND)} s ago`;
  }

  return age < HOUR ? `${Math.floor(age / MINUTE)} min ago` : `${Math.floor(age / HOUR)} h ago`;
}

function isNow(agent, now) {
  const art = currentArt(agent);

  return art.state === 'waiting' || art.state === 'stuck' || now - art.changed <= EARLIER_AFTER;
}

export function groupAgents(agents, now) {
  return [
    ['Now', agents.filter((agent) => isNow(agent, now))],
    ['Earlier', agents.filter((agent) => !isNow(agent, now))],
  ].filter(([, members]) => members.length > 0);
}

export const workingCount = (agents, now) =>
  agents.filter((agent) => shownState(currentArt(agent), now) === 'working').length;

// The art a tab watches: one by its name, or else the one the agent works on. An art with no picture
// yet is no reason to leave the last one.
export function watchedArt({ agent, art }, agents) {
  const arts = agents.find(({ name }) => name === agent)?.arts.filter(({ width }) => width) ?? [];

  return (art ? arts.find(({ name }) => name === art) : arts.at(-1)) ?? null;
}

// A stroke counts from its start, before the version moves.
export const isLive = ({ live, version, history }) => Boolean(live) && live.version === version && !history.canUndo();

// Pixel art stays sharp only at a whole zoom; art bigger than its frame shrinks to fit.
export function fittedSize(art, frame) {
  const fit = Math.min(frame.width / art.width, frame.height / art.height);
  const zoom = fit >= 1 ? Math.floor(fit) : fit;

  return { width: Math.round(art.width * zoom), height: Math.round(art.height * zoom) };
}
