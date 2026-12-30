import { byId, el } from '../dom.js';
import { activeDoc, state } from '../store.js';
import { agentOf, artNameOf, artsOf } from './arts.js';
import { showArt } from './picture.js';
import { goArt, hasArtBeside, switchArt } from './switch.js';

const THUMB = { width: 40, height: 40 };

// Each thumbnail stays while its art changes, so a press on it is never lost while an agent draws.
let thumbs = new Map();

function thumbOf(art) {
  const image = el('img', { fetchpriority: 'high', alt: '' });
  const choose = () => switchArt(artsOf(agentOf(activeDoc(), state.agents)).find(({ id }) => id === art.id));

  return el('button', { class: 'agent-thumb', type: 'button', title: art.name, 'aria-label': art.name, onClick: choose }, image);
}

function placeThumbs(arts) {
  const ids = arts.map(({ id }) => id);
  if (ids.join() === [...thumbs.keys()].join()) {
    return;
  }

  thumbs = new Map(arts.map((art) => [art.id, thumbs.get(art.id) ?? thumbOf(art)]));
  byId('agent-arts-list').replaceChildren(...thumbs.values());
}

function markCurrent(current) {
  const list = byId('agent-arts-list');
  const last = list.querySelector('[aria-current]');
  const next = thumbs.get(current?.id);
  if (last === (next ?? null)) {
    return;
  }

  last?.removeAttribute('aria-current');
  next?.setAttribute('aria-current', 'true');
  next?.scrollIntoView({ block: 'nearest', inline: 'nearest' });
}

export function renderArts() {
  const doc = activeDoc();
  const agent = agentOf(doc, state.agents);
  const arts = agent ? artsOf(agent) : [];
  const isShown = arts.length > 1;
  byId('agent-arts').hidden = !isShown;
  if (!isShown) {
    return;
  }

  const index = arts.findIndex(({ name }) => name === artNameOf(doc));
  placeThumbs(arts);
  arts.forEach((art) => showArt(thumbs.get(art.id).firstChild, art, THUMB));
  byId('agent-arts-name').textContent = agent.name;
  byId('agent-arts-number').textContent = index < 0 ? `${arts.length} pictures` : `${index + 1} of ${arts.length}`;
  byId('art-previous').disabled = !hasArtBeside(-1);
  byId('art-next').disabled = !hasArtBeside(1);
  // Last, as the name and the number take room from the row it scrolls in.
  markCurrent(arts[index]);
}

export function listenToArts() {
  byId('art-previous').addEventListener('click', () => goArt(-1));
  byId('art-next').addEventListener('click', () => goArt(1));
}
