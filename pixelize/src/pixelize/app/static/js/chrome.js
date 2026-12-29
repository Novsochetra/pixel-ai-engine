import { STATE_NAMES } from './agents/facts.js';
import { hexOf } from './colour.js';
import { closeDoc } from './documents.js';
import { byId, el } from './dom.js';
import { colourAt } from './pixels.js';
import { renderSelectBar } from './select/bar.js';
import { shownSelection } from './select/selection.js';
import { activeDoc, state, update } from './store.js';
import { landing, showsTiles } from './tiles.js';
import { zoomText } from './view.js';
import { viewGoal } from './zoom-motion.js';

// The parts around the canvas that only show the state: tabs, bars and the status line.

const TOOL_NAMES = { pencil: 'Pencil', eraser: 'Eraser', fill: 'Fill', picker: 'Pick a colour', hand: 'Move the view', select: 'Select' };

function titleOfTab({ name, live, spot }) {
  if (live) {
    return `${name}, live from ${live.agent}`;
  }

  return spot ? `${name}: ${spot.who} works on it` : name;
}

function tab(doc) {
  const title = titleOfTab(doc);

  return el('div', { class: 'tab', 'aria-current': String(doc.id === state.activeId) },
    (doc.live || doc.spot) && el('span', { class: 'agent-state', 'data-state': doc.live?.state ?? 'working', 'aria-hidden': 'true' }),
    el('button', { class: 'tab__name', type: 'button', title, 'aria-label': title, onClick: () => update({ activeId: doc.id }) }, doc.name),
    el('button', { class: 'tab__close', type: 'button', 'aria-label': `Close ${doc.name}`, title: `Close ${doc.name}`, onClick: () => closeDoc(doc.id) }, '×'));
}

let shownTabs = '';

// Built again only when a tab changes: frames that play draw the page many times a second, and a tab
// replaced between press and release would lose the click.
export function renderTabs() {
  const signature = JSON.stringify([state.activeId, state.docs.map((doc) => [doc.id, titleOfTab(doc), doc.live?.state, Boolean(doc.spot)])]);
  if (shownTabs === signature) {
    return;
  }

  shownTabs = signature;
  byId('tabs').replaceChildren(...state.docs.map(tab));
  byId('tabs').hidden = state.docs.length === 0;
}

function pressed(selector, data, value) {
  for (const button of document.querySelectorAll(selector)) {
    button.setAttribute('aria-pressed', String(button.dataset[data] === value));
  }
}

// The colour inputs follow the state, so a pick on the canvas or in the palette shows in them.
function renderColours() {
  for (const [id, slot] of [['colour', 'colour'], ['colour-second', 'second']]) {
    const input = byId(id);
    input.value = hexOf(state[slot]);
    input.parentElement.dataset.clear = String(state[slot][3] === 0);
  }
}

function titleOf(doc) {
  const shown = { agents: 'Agents', tiles: 'Tiles' }[state.page] ?? doc?.name;

  return shown ? `${shown} — Pixelize` : 'Pixelize';
}

export function renderBars() {
  const doc = activeDoc();
  const ready = Boolean(doc?.pixels);
  pressed('[data-mode]', 'mode', state.against === 'original' || state.mode === 'pixel' ? state.mode : '');
  pressed('[data-tool]', 'tool', state.tool);
  byId('tool-name').textContent = TOOL_NAMES[state.tool];
  byId('stage').dataset.tool = state.tool;
  byId('grid').setAttribute('aria-pressed', String(state.grid));
  byId('tiles').setAttribute('aria-pressed', String(ready && showsTiles(doc)));
  byId('tiles').disabled = !ready;
  renderSelectBar();
  renderColours();
  byId('zoom-level').textContent = doc?.view ? zoomText(viewGoal(doc).zoom) : '–';
  byId('title').textContent = titleOf(doc);
  byId('drop').hidden = state.docs.length > 0;
  byId('undo').disabled = !ready || !doc.history.canUndo();
  byId('redo').disabled = !ready || !doc.history.canRedo();
  for (const id of ['zoom-in', 'zoom-out', 'zoom-fit', 'export']) {
    byId(id).disabled = !ready;
  }
}

function hoverText(doc) {
  const hover = state.hover && landing(doc, state.hover.x, state.hover.y);
  if (!hover) {
    return '';
  }

  const colour = colourAt(doc.pixels, hover.x, hover.y);

  return `${hover.x}, ${hover.y}  ${colour[3] ? hexOf(colour) : 'clear'}`;
}

function selectionText() {
  const area = shownSelection()?.area;

  return area ? `selected ${area.width} × ${area.height}` : '';
}

function pixelText(doc) {
  return doc.info.pixel === null ? 'cut to width' : `own pixels ≈ ${doc.info.pixel.toFixed(1)} px`;
}

function liveText({ live }) {
  return live ? [el('span', { class: 'agent-state', 'data-state': live.state }, `Live: ${live.agent}, ${STATE_NAMES[live.state].toLowerCase()}`)] : [];
}

export function renderStatus() {
  const doc = activeDoc();
  const parts = doc?.pixels
    ? [`${doc.pixels.width} × ${doc.pixels.height} px`, `${doc.palette.length} colours`, pixelText(doc), selectionText(), hoverText(doc)]
    : [state.docs.length ? '' : 'Ready'];
  const busy = state.busy ? [el('span', { class: 'statusbar__busy' }, state.busy)] : [];
  const live = doc ? liveText(doc) : [];
  byId('status').replaceChildren(...live, ...parts.filter(Boolean).map((text) => el('span', {}, text)), ...busy);
}
