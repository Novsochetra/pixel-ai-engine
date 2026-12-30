import { drawSteps } from '/js/claude/steps.js';
import { copyBuffer } from '/js/pixels.js';
import { partOf, putPart, rectOf, wholeOf } from '/js/select/part.js';

// A part the user chose themself is the only thing that may change, whatever Claude draws beside it.
export function drawIn(buffer, steps, areas) {
  const drawn = drawSteps(buffer, steps);
  if (!areas) {
    return drawn;
  }

  const kept = copyBuffer(buffer);
  for (const area of areas) {
    const { x, y, ...size } = rectOf(area);
    putPart(kept, partOf(drawn, { x, y, ...size }), { at: { x, y }, bounds: wholeOf(kept), isSeeThrough: false });
  }

  return kept;
}

export const areasOf = (places) => (places.every(({ asked }) => asked) ? places.map(({ area }) => area) : null);
