import { answer } from '/js/api.js';
import { byId, el } from '/js/dom.js';
import { stageBox } from '/js/scenes/camera.js';
import { boxInView, canvasOf, meet } from '/js/scenes/facts.js';
import { model, onScenesChange, scenesChanged } from '/js/scenes/model.js';
import { send } from '/js/scenes/requests.js';
import { screenAt } from '/js/scenes/screen-view.js';
import { tip } from '/js/tips.js';
import { showToast } from '/js/toast.js';
import { askClaude } from './jobs.js';
import { countOf, listOf, notesOf, partToReview } from './scene-part.js';

// The reviewer looks at the part of a scene the user sees, and its remarks become notes there.

let isBusy = false;

const lookAt = ({ number }, area, scroll) =>
  fetch(`/api/scenes/look?scene=${number}&${scroll === null ? `box=${listOf(area)}` : `scroll=${scroll}`}&guides=0`).then((reply) => (reply.ok ? reply.blob() : answer(reply)));

function partInView() {
  const view = model.view && boxInView(model.view, stageBox());
  const canvas = canvasOf(model.scene);
  if (!view || !meet(view, canvas)) {
    throw new Error('Show the part of the scene to review first.');
  }

  return partToReview(view, canvas);
}

async function ask() {
  const { scene } = model;
  const scroll = model.scroll?.at ?? null;
  const area = scroll === null ? partInView() : screenAt(scene, scroll);
  const found = await askClaude('review', { query: { what: scene.name, kind: 'scene' }, body: await lookAt(scene, area, scroll) });
  if (model.chosen !== scene.number) {
    throw new Error(`You left ${scene.name} while Claude looked at it, so its notes are not kept.`);
  }

  await send([{ do: 'review', scroll, box: [area.left, area.top, area.right - 1, area.bottom - 1], places: notesOf(found.places, area) }]);
  scenesChanged({ side: 'notes', isSideShown: true });
  showToast(`${countOf(found.places)} About ${found.cents} cents.`);
}

async function review() {
  if (isBusy) {
    return;
  }

  isBusy = true;
  scenesChanged();
  try {
    await ask();
  } catch (error) {
    showToast(error.message, 'error');
  }

  isBusy = false;
  scenesChanged();
}

export function startSceneReviews(picture) {
  const button = el('button', { class: 'icon-button', id: 'scenes-review', type: 'button', onClick: review });
  button.innerHTML = picture;
  byId('scenes-do-notes').before(button);
  onScenesChange(() => {
    button.disabled = !model.scene;
    button.setAttribute('aria-busy', String(isBusy));
    tip(button, isBusy
      ? { name: 'Claude reviews this part', words: 'It can take a few minutes. You can work on.' }
      : { name: 'Review what you see', words: 'Claude marks what to fix in the part you see. It sends that part to Anthropic and costs about 10 cents of your API credit.' });
  });
}
