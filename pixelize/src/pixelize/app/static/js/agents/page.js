import { byId, el } from '../dom.js';
import { state, update } from '../store.js';
import { makeCard } from './card.js';
import { groupAgents, workingCount } from './facts.js';
import { followAgents } from './feed.js';
import { listenToViewer, openViewer, renderViewer } from './viewer.js';

const HASH = '#agents';
const TICK = 1000;
const COVERED = ['.optionsbar', '.tabs', '.workspace', '.statusbar'];

const cards = new Map();
let agents = [];

function cardOf(agent) {
  if (!cards.has(agent.id)) {
    cards.set(agent.id, makeCard((art) => {
      openViewer(agent.id, art);
      render();
    }));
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
  const working = workingCount(agents, now);
  byId('agents-count').textContent = working ? String(working) : '';
  byId('agents-toggle').setAttribute('aria-label', working ? `Agents, ${working} working` : 'Agents');
}

function render() {
  const now = Date.now();
  renderCount(now);
  if (state.page !== 'agents') {
    return;
  }

  byId('agents-empty').hidden = agents.length > 0;
  placeCards(groupAgents(agents, now));
  agents.forEach((agent) => cardOf(agent).show(agent, now));
  if (byId('art-viewer').open) {
    renderViewer(agents, now);
  }
}

function take(next) {
  agents = next;
  const ids = new Set(agents.map(({ id }) => id));
  [...cards.keys()].filter((id) => !ids.has(id)).forEach((id) => cards.delete(id));
  render();
}

// The page has an address of its own, so Back leaves it and it can be opened straight away.
function followAddress() {
  const page = location.hash === HASH ? 'agents' : 'editor';
  const isAgents = page === 'agents';
  document.body.dataset.page = page;
  byId('agents').hidden = !isAgents;
  byId('agents-toggle').setAttribute('aria-pressed', String(isAgents));
  COVERED.forEach((part) => (document.querySelector(part).inert = isAgents));
  if (!isAgents) {
    byId('art-viewer').close();
  }

  update({ page });
  render();
}

export function switchAgents() {
  location.hash = state.page === 'agents' ? '' : HASH;
}

function turnOff() {
  byId('agents-toggle').hidden = true;
  location.hash = '';
}

export function listenToAgents() {
  window.addEventListener('hashchange', followAddress);
  window.addEventListener('resize', render);
  byId('agents-toggle').addEventListener('click', switchAgents);
  byId('agents-close').addEventListener('click', switchAgents);
  listenToViewer();
  followAddress();
  followAgents(take, turnOff);
  setInterval(render, TICK);
}
