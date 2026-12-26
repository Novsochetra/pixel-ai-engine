import { byId } from '../dom.js';
import { stateLine } from './card.js';
import { currentArt } from './facts.js';
import { showArt } from './picture.js';

let open = null;

function shownArt(agents) {
  const agent = agents.find(({ id }) => id === open?.agent);

  return agent && { agent, art: agent.arts.find(({ id }) => id === open.art) ?? currentArt(agent) };
}

export function renderViewer(agents, now) {
  const shown = shownArt(agents);
  if (!shown) {
    byId('art-viewer').close();

    return;
  }

  const frame = byId('art-viewer-frame');
  byId('art-viewer-agent').textContent = shown.agent.name;
  byId('art-viewer-art').textContent = shown.art.width ? `${shown.art.name}, ${shown.art.width} × ${shown.art.height}` : shown.art.name;
  stateLine(byId('art-viewer-state'), shown.art, now);
  showArt(byId('art-viewer-image'), shown.art, { width: frame.clientWidth, height: frame.clientHeight });
}

// Without an art's number it follows the agent, from one art to the next.
export function openViewer(agent, art) {
  open = { agent, art };
  byId('art-viewer').showModal();
}

export function listenToViewer() {
  const viewer = byId('art-viewer');
  byId('art-viewer-close').addEventListener('click', () => viewer.close());
  viewer.addEventListener('click', (event) => event.target === viewer && viewer.close());
  viewer.addEventListener('close', () => (open = null));
}
