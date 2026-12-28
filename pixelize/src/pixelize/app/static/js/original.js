// Added frames make a sheet wider than the file it came from. Pixelizing may round a side by a pixel.
const ROUNDING = 2;

export function isGrown({ pixels, original }) {
  const tall = (pixels.width * original.height) / original.width;
  const wide = (pixels.height * original.width) / original.height;

  return Math.min(Math.abs(tall - pixels.height), Math.abs(wide - pixels.width)) > ROUNDING;
}

function centredIn({ width, height }, rect) {
  const scale = Math.min(rect.width / width, rect.height / height);
  const [fitWidth, fitHeight] = [width * scale, height * scale];

  return { x: rect.x + (rect.width - fitWidth) / 2, y: rect.y + (rect.height - fitHeight) / 2, width: fitWidth, height: fitHeight };
}

// Which part of the original lies under the part shown at `rect`. An added frame has none of its own,
// so the whole original shows there: for a sheet made from one figure, that is the figure.
export function originalUnder(doc, shown, rect) {
  const { original, pixels } = doc;
  if (isGrown(doc)) {
    return { part: { x: 0, y: 0, width: original.width, height: original.height }, rect: centredIn(original, rect) };
  }

  const [scaleX, scaleY] = [original.width / pixels.width, original.height / pixels.height];

  return { part: { x: shown.x * scaleX, y: shown.y * scaleY, width: shown.width * scaleX, height: shown.height * scaleY }, rect };
}
