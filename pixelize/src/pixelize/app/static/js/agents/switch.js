import { activeDoc, changed, state, update } from '../store.js';
import { showToast } from '../toast.js';
import { agentOf, artBeside, artNameOf } from './arts.js';
import { isLive } from './facts.js';
import { followLive, watchArt } from './live.js';

const openTabOf = (agent, art) => state.docs.find((doc) => agentOf(doc, state.agents) === agent && artNameOf(doc) === art.name);

let isOpening = false;

// A tab the user only looked at shows the next picture itself, so tabs do not pile up. One they drew
// on, or had reviewed, stays, and the next picture gets a tab of its own.
async function switchTo(doc, art) {
  const agent = agentOf(doc, state.agents);
  const open = openTabOf(agent, art);
  if (open) {
    update({ activeId: open.id });

    return;
  }

  if (isLive(doc) && !doc.isUsed) {
    doc.live.art = art.name;
    changed();
    followLive();

    return;
  }

  await watchArt(agent, art, true);
}

export async function switchArt(art) {
  const doc = activeDoc();
  if (!art || isOpening) {
    return;
  }

  isOpening = true;
  try {
    await switchTo(doc, art);
  } catch (error) {
    showToast(error.message, 'error');
  } finally {
    isOpening = false;
  }
}

export const hasArtBeside = (by) => Boolean(artBeside(activeDoc(), state.agents, by));

export const goArt = (by) => switchArt(artBeside(activeDoc(), state.agents, by));
