import { byId, el } from '../dom.js';
import { openPage, switchPage, turnOffPage } from '../pages.js';
import { onChange, state, update } from '../store.js';
import { showToast } from '../toast.js';
import { makeCard } from './card.js';
import { currentArt, groupAgents, workingCount } from './facts.js';
import { followServer } from './feed.js';
import { followLive, watchArt } from './live.js';

const TICK = 1000;

const cards = new Map();

function watch(agentId, artId) {
  const agent = state.agents.find(({ id }) => id === agentId);
  const art = agent.arts.find(({ id }) => id === artId) ?? currentArt(agent);
  openPage('editor');
  watchArt(agent, art, Boolean(artId)).catch((error) => showToast(error.message, 'error'));
}

function cardOf(agent) {
  if (!cards.has(agent.id)) {
    cards.set(agent.id, makeCard((artId) => watch(agent.id, artId)));
  }

  return cards.get(agent.id);
}

function section(title) {
  return el('section', { class: 'agents__group' }, el('h2', { class: 'agents__heading' }, title), el('div', { class: 'agents__cards' }));
}

// The cards are placed again only when one comes, goes or changes group, so a focused one keeps its focus.
function placeCards(groups) {
  const list = byId('agents-list');
  const signature = JSON.stringify(groups.map(([title, members]) => [title, members.map(({ id }) => id)]));
  if (list.dataset.shown === signature) {
    return;
  }

  list.dataset.shown = signature;
  list.replaceChildren(...groups.map(([title, members]) => {
    const group = section(title);
    group.lastChild.append(...members.map((agent) => cardOf(agent).card));

    return group;
  }));
}

function renderCount(now) {
  const working = workingCount(state.agents, now);
  byId('agents-count').textContent = working ? String(working) : '';
  byId('agents-toggle').setAttribute('aria-label', working ? `Agents, ${working} working` : 'Agents');
}

function render() {
  const now = Date.now();
  renderCount(now);
  if (state.page !== 'agents') {
    return;
  }

  byId('agents-empty').hidden = state.agents.length > 0;
  placeCards(groupAgents(state.agents, now));
  state.agents.forEach((agent) => cardOf(agent).show(agent, now));
}

function take(next) {
  update({ agents: next });
  const ids = new Set(next.map(({ id }) => id));
  [...cards.keys()].filter((id) => !ids.has(id)).forEach((id) => cards.delete(id));
  followLive();
  render();
}

// The cards are drawn when the page opens; the editor's other changes are none of theirs.
let shownPage = '';
function renderOnOpen({ page }) {
  if (shownPage !== page) {
    shownPage = page;
    render();
  }
}

export const switchAgents = () => switchPage('agents');

export function listenToAgents() {
  window.addEventListener('resize', render);
  onChange(renderOnOpen);
  render();
  followServer('/api/agents', {
    onNews: ({ agents: next }) => take(next),
    onOff: () => turnOffPage('agents'),
    isLive: () => state.page !== 'tiles',
  });
  setInterval(() => {
    followLive();
    render();
  }, TICK);
}
