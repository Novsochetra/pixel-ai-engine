import { layOf, placesOf } from './scroll.js';

// What a scene says about its layers. Nothing here touches the page.

export const byNumber = (rows, id) => rows.find((row) => row.id === id) ?? null;

export const groupOf = (scene, layer) => (layer.group ? byNumber(scene.groups, layer.group) : null);

export const pictureOf = (scene, layer) => byNumber(scene.pictures, layer.picture);

export const isHidden = (scene, layer) => layer.is_hidden || Boolean(groupOf(scene, layer)?.is_hidden);

export const isLocked = (scene, layer) => layer.is_locked || Boolean(groupOf(scene, layer)?.is_locked);

export const isChosen = (selected, layer) => selected.has(layer.id) || selected.has(layer.group);

export const chosenLayers = (scene, selected) => scene.layers.filter((layer) => isChosen(selected, layer));

export function boxOf(scene, layer) {
  const { width, height } = pictureOf(scene, layer);

  return { left: layer.x, top: layer.y, right: layer.x + width, bottom: layer.y + height };
}

export const meet = (one, other) => one.left < other.right && other.left < one.right && one.top < other.bottom && other.top < one.bottom;

export function boxAround(boxes) {
  if (!boxes.length) {
    return null;
  }

  return {
    left: Math.min(...boxes.map(({ left }) => left)),
    top: Math.min(...boxes.map(({ top }) => top)),
    right: Math.max(...boxes.map(({ right }) => right)),
    bottom: Math.max(...boxes.map(({ bottom }) => bottom)),
  };
}

export const boxBetween = (one, other) => ({
  left: Math.round(Math.min(one.x, other.x)),
  top: Math.round(Math.min(one.y, other.y)),
  right: Math.round(Math.max(one.x, other.x)),
  bottom: Math.round(Math.max(one.y, other.y)),
});

export const frameOf = (scene) => ({
  left: scene.frame_x,
  top: scene.frame_y,
  right: scene.frame_x + scene.frame_width,
  bottom: scene.frame_y + scene.frame_height,
});

export const canvasOf = ({ width, height }) => ({ left: 0, top: 0, right: width, bottom: height });

export function boxInView(view, { width, height }) {
  const [left, top] = [-view.x / view.zoom, -view.y / view.zoom];

  return { left, top, right: left + width / view.zoom, bottom: top + height / view.zoom };
}

// The front one with a drawn pixel there. A locked layer lets the press through to what lies behind it.
export function layerAt(scene, { x, y }, isDrawnAt) {
  const lay = layOf(scene);

  return scene.layers.findLast((layer) => {
    const picture = pictureOf(scene, layer);
    const [place] = placesOf(layer, picture.width, [Math.floor(x), Math.floor(x) + 1], lay);
    const isInside = place && y >= layer.y && y < layer.y + picture.height;
    if (!isInside || isHidden(scene, layer) || isLocked(scene, layer)) {
      return false;
    }

    const across = Math.floor(x) - place.x;

    return isDrawnAt(picture, layer.is_mirrored ? picture.width - 1 - across : across, Math.floor(y) - layer.y);
  }) ?? null;
}

export const layersInside = (scene, box) =>
  scene.layers.filter((layer) => !isHidden(scene, layer) && !isLocked(scene, layer) && meet(boxOf(scene, layer), box));

// The list from the front to the back. The layers of a group lie together under its own row.
export function rowsOf(scene, { folded, seen = null }) {
  const rows = [];
  let group = null;
  for (const layer of scene.layers.toReversed()) {
    if (seen && !meet(boxOf(scene, layer), seen)) {
      continue;
    }

    if (layer.group && layer.group !== group) {
      rows.push({ kind: 'group', row: byNumber(scene.groups, layer.group) });
    }

    ({ group } = layer);
    if (!layer.group || !folded.has(layer.group)) {
      rows.push({ kind: 'layer', row: layer });
    }
  }

  return rows;
}

export const copiesOf = (scene, picture) => scene.layers.filter((layer) => layer.picture === picture).length;

export const isPainting = (picture) => picture.colours === null;

// One that another took away is chosen no more.
export function stillThere(scene, selected) {
  const known = new Set([...scene.layers, ...scene.groups].map(({ id }) => id));

  return new Set([...selected].filter((id) => known.has(id)));
}
