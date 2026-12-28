import { byId } from '/shared/js/dom.js';
import { getScan, getScans, send } from './api.js';
import { afterThis, shownMarks, stepFrom } from './marks.js';
import { draw, drawStage, enterZone } from './show.js';
import { showPictures, stageSize } from './stage.js';
import { state, zoneNow } from './state.js';
import { toast } from './toast.js';
import { closeTo, fitted, nextLevel, zoomedAt } from './view.js';

const SAID = { fixed: 'Marked as fixed.', fine: 'It is fine. It will not be marked again.', open: 'Open again.' };

const marksNow = () => shownMarks(state.data.report.marks, state.zone, state.shown);

export async function refresh() {
  [state.scans, state.data] = await Promise.all([getScans(), getScan(state.scan)]);
}

// Each action tells its own failure, so no press ends in silence.
async function tried(work) {
  try {
    await work();
  } catch (error) {
    toast(error.message);
  }
}

export const openScan = (scan) =>
  tried(async () => {
    state.scan = scan;
    await refresh();
    enterZone(state.data.zones[0].id);
  });

export function choose(mark) {
  state.chosen = mark?.id ?? null;
  if (mark) {
    state.whole = false;
    state.view = closeTo(mark, stageSize());
  }

  draw();
}

export const settle = (mark, to) =>
  tried(async () => {
    const next = afterThis(marksNow(), mark.id);
    const before = mark.state;
    await send('state', { scan: state.scan, id: mark.id, state: to });
    await refresh();
    choose(next);
    toast(SAID[to], () => settle({ ...mark, state: to }, before));
  });

export const remove = (mark) =>
  tried(async () => {
    const next = afterThis(marksNow(), mark.id);
    await send('remove', { scan: state.scan, id: mark.id });
    await refresh();
    choose(next);
    toast('Your circle is gone.', () => saveCircle(mark, mark.words));
  });

export const saveCircle = ({ x, y, width, height }, words) =>
  tried(async () => {
    const mark = await send('circle', { scan: state.scan, zone: state.zone, x, y, width, height, words });
    stopCircling();
    await refresh();
    state.shown = 'open';
    state.chosen = mark.id;
    draw();
    toast('Saved. It is in your book of bad examples too.');
  });

export function startCircling() {
  state.circling = true;
  draw();
}

export function stopCircling() {
  state.circling = false;
  state.circle = null;
  byId('note').hidden = true;
  byId('words').value = '';
  draw();
}

export function step(by) {
  const mark = stepFrom(marksNow(), state.chosen, by);
  if (mark) {
    choose(mark);
  }
}

export function showKind(kind) {
  state.kind = kind;
  showPictures();
  draw();
}

export function showDone(shown) {
  state.shown = shown;
  state.chosen = null;
  draw();
}

export function zoomTo(zoom, point = { x: stageSize().width / 2, y: stageSize().height / 2 }) {
  state.whole = false;
  state.view = zoomedAt(state.view, point, zoom);
  drawStage();
}

export const zoomStep = (larger, point) => zoomTo(nextLevel(state.view.zoom, larger), point);

export function showWhole() {
  state.whole = true;
  state.view = fitted(zoneNow(), stageSize());
  drawStage();
}

export const chosenMark = () => marksNow().find((mark) => mark.id === state.chosen) ?? null;
