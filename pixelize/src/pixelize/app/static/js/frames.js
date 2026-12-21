// Asks made in the same frame share one paint. A waiting paint is never cancelled and asked for
// again: an animation asks in every frame, so it would put its own paint off until it ended.
export function oncePerFrame(paint) {
  let waiting = false;

  return () => {
    if (waiting) {
      return;
    }

    waiting = true;
    requestAnimationFrame((now) => {
      waiting = false;
      paint(now);
    });
  };
}
