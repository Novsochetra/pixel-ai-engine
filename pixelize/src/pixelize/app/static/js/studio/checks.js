import { hexOf } from '../colour.js';
import { colourAt } from '../pixels.js';
import { framesOf, shownRect } from '../player/sheet.js';

function isolated(pixels, rect, x, y) {
  for (let j = Math.max(rect.y, y - 1); j <= Math.min(rect.y + rect.height - 1, y + 1); j++) {
    for (let i = Math.max(rect.x, x - 1); i <= Math.min(rect.x + rect.width - 1, x + 1); i++) {
      if ((i !== x || j !== y) && pixels.data[(j * pixels.width + i) * 4 + 3]) {
        return false;
      }
    }
  }

  return true;
}

function scan(pixels, rect, palette, warn) {
  let left = Infinity, right = -1, top = Infinity, bottom = -1;
  for (let y = rect.y; y < rect.y + rect.height; y++) {
    for (let x = rect.x; x < rect.x + rect.width; x++) {
      const alpha = pixels.data[(y * pixels.width + x) * 4 + 3];
      if (!alpha) {
        continue;
      }

      left = Math.min(left, x);
      top = Math.min(top, y);
      right = Math.max(right, x);
      bottom = y;
      if (alpha !== 255) {
        warn('Partial alpha', x, y);
      }
      if (palette && !palette.has(hexOf(colourAt(pixels, x, y)))) {
        warn('Outside palette', x, y);
      }
      if (isolated(pixels, rect, x, y)) {
        warn('Isolated pixel', x, y);
      }
    }
  }

  if (bottom < 0) {
    warn('Empty frame', rect.x, rect.y);
    return null;
  }

  return { centre: (left + right) / 2 - rect.x, foot: bottom - rect.y, height: bottom - top + 1 };
}

export function checks(doc) {
  const frames = doc.sheet ? framesOf(doc) : [shownRect(doc)];
  const palette = doc.allowed && new Set(doc.allowed);
  const issues = [];
  const counts = {};
  function warn(frame, type, x, y) {
    counts[type] = (counts[type] ?? 0) + 1;
    if (counts[type] <= 10) {
      issues.push({ frame: frame + 1, type, x, y });
    }
  }

  const bounds = frames.map((rect, i) => scan(doc.pixels, rect, palette, warn.bind(null, i)));
  bounds.forEach((box, i) => {
    const prev = bounds.at(i - 1);
    if (!box || !prev) {
      return;
    }

    const { x, y } = frames[i];
    if (Math.abs(box.foot - prev.foot) > 1) warn(i, 'Baseline jump', x, y);
    if (Math.abs(box.centre - prev.centre) > 1) warn(i, 'Centre shift', x, y);
    if (Math.abs(box.height - prev.height) > Math.max(2, prev.height / 4)) warn(i, 'Height change', x, y);
  });

  return { frames: frames.length, counts, issues };
}
