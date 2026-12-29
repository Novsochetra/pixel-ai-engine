// Where each layer shows while the game's screen goes along the scene. scenes/scroll.py says the same for the server's
// drawings. Nothing here touches the page.

const EVERYWHERE = [-Infinity, Infinity];

export const hasOwnWay = ({ speed, is_repeated: isRepeated }) => speed !== 1 || isRepeated;

const startsOf = (layers) => [...new Set(layers.filter(hasOwnWay).map(({ start }) => start))].sort((one, other) => one - other);

// `at` is where the screen's left edge is, or null while the scene lies still.
export const layOf = (scene, at = null) => ({ starts: startsOf(scene.layers), width: scene.width, at });

// A whole mission has a sky for each zone: one shows from its own start to the start of the next.
function stretchOf({ start }, starts) {
  const at = starts.indexOf(start);

  return [at > 0 ? start : -Infinity, starts[at + 1] ?? Infinity];
}

// The game shifts a layer on the screen by the camera's way times its speed, and rounds that to whole pixels.
const scrolled = ({ x, start, speed }, at) => at + Math.floor(x - start - (at - start) * speed + 0.5);

function shownPlace(layer, { starts, width, at }) {
  if (!hasOwnWay(layer)) {
    return { x: layer.x, span: EVERYWHERE };
  }

  const [low, high] = stretchOf(layer, starts);
  if (at !== null && layer.speed !== 1) {
    return at >= low && at < high ? { x: scrolled(layer, at), span: EVERYWHERE } : null;
  }

  return { x: layer.x, span: layer.is_repeated ? [Math.max(low, 0), Math.min(high, width)] : EVERYWHERE };
}

// Every place a picture of this width shows at, in the scene's own pixels, as far as the span given reaches.
export function placesOf(layer, width, [left, right], lay) {
  const place = shownPlace(layer, lay);
  if (!place) {
    return [];
  }

  const span = [Math.max(place.span[0], left), Math.min(place.span[1], right)];
  if (!layer.is_repeated) {
    return Math.max(place.x, span[0]) < Math.min(place.x + width, span[1]) ? [{ x: place.x, span }] : [];
  }

  const places = [];
  for (let x = place.x + Math.floor((span[0] - place.x) / width) * width; x < span[1]; x += width) {
    places.push({ x, span });
  }

  return places;
}

export const farthest = (scene) => Math.max(0, scene.width - scene.frame_width);

export const inReach = (scene, at) => Math.min(Math.max(Math.round(at), 0), farthest(scene));

// Playing walks to the end of the scene and back.
export function walked({ at, way }, scene, distance) {
  const next = at + way * distance;
  const end = farthest(scene);
  if (next >= end || next <= 0) {
    return { at: next >= end ? end : 0, way: next >= end ? -1 : 1 };
  }

  return { at: next, way };
}
