import { byId, el } from '../dom.js';
import { pause } from '../player/playback.js';
import { shownSelection } from '../select/selection.js';
import { activeDoc, changed, onChange, state } from '../store.js';
import { showToast } from '../toast.js';
import { startBefore } from '../work/before.js';
import { showBefore, showOriginal } from '../work/compare.js';
import { goTo } from '../work/go-to.js';
import { exportLoop, registerStudio } from './actions.js';
import { checks } from './checks.js';
import { startVfx } from '../vfx/page.js';
import { lockPalette } from './guard.js';
import { decide, nextRound, withoutRounds } from './rounds.js';

let previous;
let rendered;
let checked;

function render() {
  const doc = activeDoc();
  const ready = Boolean(doc?.pixels);
  const round = doc?.rounds?.at(-1);
  const key = JSON.stringify([doc?.id, doc?.version, doc?.sheet?.grid, doc?.sheet?.row, doc?.studioVersion]);
  byId('lock-area').disabled = !shownSelection()?.area;
  const signature = key + ':' + ready;
  if (rendered === signature) return;
  rendered = signature;
  if (checked !== key) {
    byId('check-results').replaceChildren();
    checked = key;
  }
  if (!doc?.reference) byId('ref-preview').removeAttribute('src');
  if (previous !== doc) byId('review-note').value = '';
  previous = doc;
  byId('ref-file').disabled = !ready;
  byId('ref-remove').hidden = byId('ref-preview').hidden = !doc?.reference;
  if (doc?.reference && byId('ref-preview').src !== doc.reference.url) byId('ref-preview').src = doc.reference.url;
  byId('unlock-areas').disabled = !doc?.locks?.length;
  byId('unlock-areas').textContent = `Clear locks (${doc?.locks?.length ?? 0})`;
  byId('lock-colours').disabled = byId('review-start').disabled = byId('run-checks').disabled = !ready;
  byId('lock-colours').textContent = doc?.allowed ? `Unlock palette (${doc.allowed.length})` : 'Lock palette';
  byId('loop-export').disabled = !doc?.sheet;
  byId('review-body').hidden = !round;
  byId('review-start').hidden = Boolean(round);
  byId('round-count').textContent = round ? `Pass ${doc.rounds.length}` : '';
  if (round) {
    byId('review-status').textContent = [round.note, ...round.agents, `${round.changes.size} pixel${round.changes.size === 1 ? '' : 's'} touched`].filter(Boolean).join(' · ');
  }
}

function run(doc) {
  const { frames, counts, issues } = checks(doc);
  const totals = Object.entries(counts).map(([label, n]) => `${label} × ${n}`).join(', ');
  byId('check-results').replaceChildren(el('p', { class: 'note' }, `${frames} frame(s) · ${totals || 'No warnings'}`),
    ...issues.map(({ frame, type, x, y }) => el('button', {
      class: 'secondary-button', onClick: () => {
        pause();
        goTo(doc, { x, y, width: 1, height: 1 });
      },
    }, `#${frame} · ${type} (${x}, ${y})`)));
}

async function reference(doc) {
  const input = byId('ref-file');
  const file = input.files[0];
  if (!file) return;
  input.value = '';
  const image = await createImageBitmap(file);
  const scale = Math.min(1, 1024 / Math.max(image.width, image.height));
  const canvas = el('canvas', { width: Math.max(1, Math.round(image.width * scale)), height: Math.max(1, Math.round(image.height * scale)) });
  canvas.getContext('2d').drawImage(image, 0, 0, canvas.width, canvas.height);
  image.close();
  doc.reference = { url: canvas.toDataURL(), name: file.name };
}

function bind(id, action, save = false) {
  byId(id).addEventListener(id === 'ref-file' ? 'change' : 'click', async () => {
    const doc = activeDoc();
    try {
      await action(doc);
      if (save) {
        doc.studioVersion = (doc.studioVersion ?? 0) + 1;
        changed();
      }
    } catch (error) {
      showToast(error.message, 'error');
    }
  });
}

function reviewButtons() {
  bind('review-start', (doc) => nextRound(doc), true);
  bind('review-next', (doc) => {
    nextRound(doc, byId('review-note').value.trim());
    byId('review-note').value = '';
    showOriginal('pixel');
  }, true);
  for (const which of ['round', 'all']) {
    bind('compare-' + which, (doc) => {
      pause();
      startBefore(doc, withoutRounds(doc, which === 'all' ? doc.rounds.length : 1).pixels);
      state.split = 0.5;
      showBefore('split');
    });
  }
  for (const choice of ['last', 'reject', 'accept']) {
    bind('review-' + choice, (doc) => {
      const skipped = decide(doc, choice);
      showOriginal('pixel');
      if (skipped) showToast(`Kept ${skipped} pixels changed since the AI edit.`);
    }, true);
  }
}

export function startStudio() {
  registerStudio();
  reviewButtons();
  startVfx();
  bind('ref-file', reference, true);
  bind('ref-remove', (doc) => { doc.reference = null; }, true);
  bind('lock-area', (doc) => { (doc.locks ??= []).push({ ...shownSelection().area }); }, true);
  bind('unlock-areas', (doc) => { doc.locks = []; }, true);
  bind('lock-colours', (doc) => {
    if (doc.allowed) doc.allowed = null;
    else lockPalette(doc);
  }, true);
  bind('run-checks', run);
  bind('loop-export', (doc) => exportLoop(doc, byId('loop-format').value));
  onChange(render);
  render();
}
