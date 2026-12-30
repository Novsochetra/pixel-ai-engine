import { touched } from '../changes.js';
import { AS_IT_IS, openPicture, pixelsOf } from '../documents.js';
import { changed, state, update } from '../store.js';
import { showToast } from '../toast.js';
import { dropBefore } from '../work/before.js';
import { noteDraw } from '../work/spot.js';
import { isLive, shownState, watchedArt } from './facts.js';
import { addressOf } from './picture.js';

// A tab can show an agent's art live. It stops at the user's first own change, so the agent's next
// picture never takes that away.

async function fileOf(art) {
  const reply = await fetch(addressOf(art));
  if (!reply.ok) {
    throw new Error(`${art.name} is no longer kept.`);
  }

  return new File([await reply.blob()], `${art.name}.png`, { type: 'image/png' });
}

function isSamePicture(one, other) {
  return one?.width === other.width && one.height === other.height && one.data.every((value, i) => value === other.data[i]);
}

// What an agent draws with Claude's tools can be open in this very window, and is live already.
async function openCopy(agent, art) {
  const file = await fileOf(art);
  const pixels = await pixelsOf(file);
  const known = state.docs.find((doc) => doc.name === art.name && isSamePicture(doc.pixels, pixels));
  if (known) {
    known.from ??= agent.name;
    update({ activeId: known.id });

    return null;
  }

  return openPicture(file, { ...state.settings, width: AS_IT_IS });
}

// `only` holds the tab to this art; else it goes with the agent from one art to the next.
export async function watchArt(agent, art, only) {
  const watch = { agent: agent.name, art: only ? art.name : null };
  const open = state.docs.find((doc) => isLive(doc) && doc.live.id === art.id);
  if (open) {
    Object.assign(open.live, watch);
    update({ activeId: open.id });

    return;
  }

  const doc = await openCopy(agent, art);
  if (doc) {
    doc.from = agent.name;
    doc.live = { ...watch, id: art.id, drawn: art.drawn, version: doc.version, state: shownState(art, Date.now()), isLoading: false };
    // The row of its other pictures shows from now on and takes room, so the picture is fitted again.
    doc.view = null;
    changed();
  }
}

async function showNext(doc, art) {
  const file = await fileOf(art);
  const [original, pixels] = await Promise.all([createImageBitmap(file), pixelsOf(file)]);
  if (!isLive(doc)) {
    return;
  }

  const isOther = doc.live.id !== art.id;
  const isResized = doc.pixels.width !== pixels.width || doc.pixels.height !== pixels.height;
  const before = doc.pixels;
  Object.assign(doc, { name: art.name, file, original, pixels });
  Object.assign(doc.live, { id: art.id, drawn: art.drawn, version: doc.version + 1 });
  doc.sheet = isOther ? null : doc.sheet;
  doc.closed = isOther ? null : doc.closed;
  doc.view = isOther || isResized ? null : doc.view;
  touched(doc);
  if (isOther) {
    dropBefore(doc);
  } else {
    noteDraw(doc, before, doc.live.agent);
  }
}

// One picture at a time, so an older one can never land on a newer.
async function follow(doc, art) {
  const { live } = doc;
  if (live.isLoading || (live.id === art.id && live.drawn === art.drawn)) {
    return;
  }

  live.isLoading = true;
  try {
    await showNext(doc, art);
    live.isLoading = false;
    followLive();
  } catch {
    live.isLoading = false;
  }
}

function letGo(doc) {
  showToast(`${doc.name} is yours now: it no longer follows ${doc.live.agent}`);
  doc.live = null;
  changed();
}

export function followLive() {
  for (const doc of state.docs.filter(({ live }) => live)) {
    const art = watchedArt(doc.live, state.agents);
    if (!isLive(doc)) {
      letGo(doc);
    } else if (art) {
      showState(doc, shownState(art, Date.now()));
      follow(doc, art);
    }
  }
}

function showState(doc, next) {
  if (doc.live.state !== next) {
    doc.live.state = next;
    changed();
  }
}
