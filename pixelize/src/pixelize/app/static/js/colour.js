// Colours are [r, g, b, a] arrays of 0 to 255, as in a canvas's pixel data.

export const hexOf = ([red, green, blue]) =>
  `#${[red, green, blue].map((channel) => channel.toString(16).padStart(2, '0')).join('')}`;

export function rgbOf(hex) {
  const value = Number.parseInt(hex.replace('#', ''), 16);

  return [(value >> 16) & 255, (value >> 8) & 255, value & 255, 255];
}

export const CLEAR = [0, 0, 0, 0];

// A picked colour is drawn solid, or clear when the pixel was clear.
export const pickedColour = (colour) => (colour[3] ? [...colour.slice(0, 3), 255] : CLEAR);

export const keyOf = ([red, green, blue, alpha]) =>
  ((red << 24) | (green << 16) | (blue << 8) | alpha) >>> 0;

export const sameColour = (one, other) => keyOf(one) === keyOf(other);

function linear(channel) {
  const value = channel / 255;

  return value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4;
}

// OKLab, where equal distances look equally different: RGB calls a dark green and a dark blue close.
export function oklab([red, green, blue]) {
  const [r, g, b] = [red, green, blue].map(linear);
  const long = Math.cbrt(0.4122 * r + 0.5363 * g + 0.0514 * b);
  const medium = Math.cbrt(0.2119 * r + 0.6807 * g + 0.1074 * b);
  const short = Math.cbrt(0.0883 * r + 0.2817 * g + 0.63 * b);

  return [
    0.2105 * long + 0.7936 * medium - 0.0041 * short,
    1.978 * long - 2.4286 * medium + 0.4506 * short,
    0.0259 * long + 0.7828 * medium - 0.8087 * short,
  ];
}

const distance = (one, other) => one.reduce((sum, value, i) => sum + (value - other[i]) ** 2, 0);

export function nearest(colour, palette) {
  const target = oklab(colour);
  let best = palette[0];
  let bestDistance = Infinity;

  for (const option of palette) {
    const gap = distance(target, oklab(option));
    if (gap < bestDistance) {
      best = option;
      bestDistance = gap;
    }
  }

  return best;
}
