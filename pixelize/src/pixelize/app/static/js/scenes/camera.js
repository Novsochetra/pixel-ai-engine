import { byId } from '../dom.js';
import { centred, fitZoom, wheelZoom, zoomAround, zoomIn, zoomOut } from '../view.js';
import { canvasOf, frameOf } from './facts.js';
import { model, scenesChanged } from './model.js';

// Where one looks at the scene from. The view tells where the scene's corner lies on the stage, and how big it shows.

const ROUND_IT = 0.95;

export function stageBox() {
  const { clientWidth: width, clientHeight: height } = byId('scenes-canvas');
  const side = byId('scenes-side');
  if (side.hidden) {
    return { width, height };
  }

  // On a phone the list lies under the scene, not beside it.
  const isBeside = side.offsetHeight >= height;

  return isBeside ? { width: width - side.offsetWidth, height } : { width, height: height - side.offsetHeight };
}

// The spot of the scene under a spot of the stage.
export const scenePoint = ({ x, y }) => ({ x: (x - model.view.x) / model.view.zoom, y: (y - model.view.y) / model.view.zoom });

export const setView = (view) => scenesChanged({ view });

export function showBox({ left, top, right, bottom }, share = 1) {
  const stage = stageBox();
  if (!stage.width || !stage.height) {
    return;
  }

  const [width, height] = [right - left, bottom - top];
  const zoom = fitZoom(width / share, height / share, stage.width, stage.height);
  const { x, y } = centred(width, height, stage.width, stage.height, zoom);
  setView({ zoom, x: x - left * zoom, y: y - top * zoom });
}

export const showWhole = () => showBox(canvasOf(model.scene));

export const showScreen = () => showBox(frameOf(model.scene), ROUND_IT);

export const middlePoint = () => {
  const { width, height } = stageBox();

  const { x, y } = scenePoint({ x: width / 2, y: height / 2 });

  return { x: Math.round(x), y: Math.round(y) };
};

const zoomTo = (next) => () => {
  const { width, height } = stageBox();
  setView(zoomAround(model.view, next(model.view.zoom), width / 2, height / 2));
};

export const lookCloser = zoomTo(zoomIn);
export const stepBack = zoomTo(zoomOut);

// A zone begins at the left edge of what one sees.
export function goToMark({ x }) {
  const { zoom } = model.view;
  setView({ ...model.view, x: Math.round(24 - x * zoom) });
}

export function goToBox(box) {
  const { zoom } = model.view;
  const { width, height } = stageBox();
  setView({ zoom, x: Math.round(width / 2 - ((box.left + box.right) / 2) * zoom), y: Math.round(height / 2 - ((box.top + box.bottom) / 2) * zoom) });
}

export function wheel(event, { x, y }) {
  const { view } = model;
  if (!view) {
    return;
  }

  event.preventDefault();
  const isSideways = event.shiftKey || (Math.abs(event.deltaX) > Math.abs(event.deltaY) && !event.ctrlKey);
  setView(isSideways ? { ...view, x: view.x - (event.deltaX || event.deltaY) } : zoomAround(view, wheelZoom(view.zoom, event), x, y));
}
