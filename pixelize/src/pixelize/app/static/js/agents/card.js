import { el } from '../dom.js';
import { ageText, currentArt, shownState, STATE_NAMES } from './facts.js';
import { showArt } from './picture.js';

const THUMB = { width: 32, height: 32 };
const MOST_THUMBS = 7;

function thumb(art, onOpen) {
  const image = el('img', { fetchpriority: 'high', alt: '' });
  showArt(image, art, THUMB);

  return el('button', { class: 'agent-thumb', type: 'button', title: art.name, 'aria-label': `Watch ${art.name} in the editor`, onClick: () => onOpen(art.id) }, image);
}

const moreButton = (others, onOpen) =>
  el('button', { class: 'agent-thumb agent-thumb--more', type: 'button', title: 'See all its pictures in the editor', 'aria-label': `See ${others} more pictures in the editor`, onClick: () => onOpen() }, `+${others}`);

function fillEarlier(row, agent, onOpen) {
  const earlier = agent.arts.slice(0, -1).filter((art) => art.width).reverse();
  const shown = earlier.slice(0, MOST_THUMBS);
  const others = earlier.length - shown.length;
  const signature = [...shown.map((art) => `${art.id}:${art.drawn}`), others].join();
  row.hidden = earlier.length === 0;
  if (row.dataset.shown !== signature) {
    row.dataset.shown = signature;
    row.replaceChildren(...shown.map((art) => thumb(art, onOpen)), ...(others ? [moreButton(others, onOpen)] : []));
  }
}

export function stateLine(line, art, now) {
  const state = shownState(art, now);
  line.dataset.state = state;
  line.textContent = `${STATE_NAMES[state]}, ${ageText(art.changed, now)}`;
}

// `onOpen` gets the number of an earlier art, or nothing for the art the agent works on now.
export function makeCard(onOpen) {
  const image = el('img', { fetchpriority: 'high', alt: '' });
  const frame = el('button', { class: 'agent-card__art', type: 'button', title: 'Watch it in the editor', onClick: () => onOpen() }, image);
  const name = el('h3', { class: 'agent-card__name' });
  const artName = el('p', { class: 'agent-card__art-name' });
  const state = el('p', { class: 'agent-state' });
  const note = el('p', { class: 'agent-card__note' });
  const earlier = el('div', { class: 'agent-card__earlier', role: 'group', 'aria-label': 'Earlier art' });
  const card = el('article', { class: 'agent-card' }, frame, el('div', { class: 'agent-card__facts' }, name, artName, state, note), earlier);

  const show = (agent, now) => {
    const art = currentArt(agent);
    name.textContent = agent.name;
    artName.textContent = art.name;
    artName.title = art.name;
    note.textContent = art.note;
    note.hidden = !art.note;
    stateLine(state, art, now);
    frame.setAttribute('aria-label', `Watch ${art.name} in the editor`);
    frame.disabled = !art.width;
    showArt(image, art, { width: frame.clientWidth, height: frame.clientHeight });
    fillEarlier(earlier, agent, onOpen);
  };

  return { card, show };
}
