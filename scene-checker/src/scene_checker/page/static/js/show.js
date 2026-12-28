import { byId, el } from '/shared/js/dom.js';
import { showList, showUnchecked } from './list.js';
import { openIn } from './marks.js';
import { showPictures, showStage, stageSize } from './stage.js';
import { kindsHere, state, zoneNow } from './state.js';
import { fitted } from './view.js';

const KINDS = { full: 'All', plain: 'No people', ground: 'Ground' };

// The actions live in acts.js, which draws through here; they are handed in once at the start.
let actions = {};
export const useActions = (given) => {
  actions = given;
};

export function drawStage() {
  showStage(actions.choose);
}

function showChoices() {
  byId('scans').hidden = state.scans.length < 2;
  byId('scans').replaceChildren(
    ...state.scans.map(({ scan, scene, open }) => el('option', { value: String(scan) }, `${scene} (${open})`)),
  );
  byId('scans').value = String(state.scan);

  const { zones, report } = state.data;
  byId('zones').hidden = zones.length < 2;
  byId('zones').replaceChildren(
    ...zones.map(({ id, name }) => el('option', { value: id }, `${name} (${openIn(report.marks, id)})`)),
  );
  byId('zones').value = state.zone;
}

function showKinds() {
  const kinds = kindsHere();
  byId('kinds').hidden = kinds.length < 2;
  byId('kinds').replaceChildren(
    ...kinds.map((kind) =>
      el(
        'button',
        { type: 'button', 'aria-pressed': String(kind === state.kind), onClick: () => actions.showKind(kind) },
        KINDS[kind],
      ),
    ),
  );
}

export function draw() {
  showChoices();
  showKinds();
  showList(actions);
  showUnchecked();
  byId('circle').setAttribute('aria-pressed', String(state.circling));
  drawStage();
}

export function enterZone(id) {
  state.zone = id;
  state.chosen = null;
  state.whole = true;
  state.kind = kindsHere().includes(state.kind) ? state.kind : kindsHere()[0];
  state.view = fitted(zoneNow(), stageSize());
  showPictures();
  draw();
}
