import { rgbOf } from '../colour.js';
import { makeBuffer, paint } from '../pixels.js';
import { addAnimation, layer } from './model.js';

const colours = Object.fromEntries(Object.entries({
  x: '#212039', p: '#433456', b: '#67508a', h: '#a07ac5', t: '#159795', l: '#68e2bf',
  s: '#ffaf71', y: '#ffe7a3', r: '#c64139', o: '#ff7740', w: '#fff5dc',
}).map(([key, hex]) => [key, rgbOf(hex)]));

const hood = [
  '.....xxxxxx.....', '...xxtttlltxx...', '..xtttlllltttx..', '.xtlltttttttttx.',
  '.xltttttttxxxxtx', 'xtttttttxxppppxx', 'xttttttxppsssssx', 'xtttttxpsyyxyyxx',
  'xpttttxpsyyxyyxx', '.xptttxpsssssssx', '..xppptxxxxxxxyx', '...xxxxxxxxxxxx.',
];
const coat = [
  '..xrrrrrooox.', '.xxooorrrrx..', 'xbhxbbppyxbx.', 'xbpxbbyppxsx.',
  'xsxxbbpppxxx.', '.xxpppppppx..', '..xxxxxxxxx..',
];

function stamp(pixels, x, y, rows) {
  rows.forEach((row, j) => [...row].forEach((c, i) => {
    if (colours[c]) paint(pixels, x + i, y + j, colours[c]);
  }));
}

function sampleFrame(body, cape, i, walking) {
  const x = i * 32;
  const rise = walking ? Number(i % 4 === 2) : Number(i === 2);
  const step = walking ? Math.round(3 * Math.sin(i * Math.PI / 4)) : 0;
  stamp(cape, x + 3, 16 - rise, ['.....xxxxxx', '...xxrooorrx', '..xroorrrrx', '.xorrxxrrx', 'xrrxx..xx', 'xxx']);
  stamp(cape, x + 2, 21 - rise + i % 2, ['.xx', 'xox', '.x.']);
  const lift = walking ? Math.round(2 * Math.cos(i * Math.PI / 4)) : 0;
  stamp(body, x + 10 + step, 25 - Math.max(0, lift), ['xppx.', 'xppx.', 'xbppx', 'xxxxx']);
  stamp(body, x + 16 - step, 25 + Math.min(0, lift), ['xpbx..', 'xpbx..', 'xbbppx', 'xxxxxx']);
  stamp(body, x + 8, 9 - rise, hood);
  stamp(body, x + 10, 19 - rise, coat);
  stamp(body, x + 10, 5 - rise, ['...xx', '..xyx', '.xyox', 'xsox.', '.xx..']);
}

export function sample(actor) {
  actor.ground = actor.pivotY = 29;
  addAnimation(actor, { animation: 'Walk', count: 8 });
  actor.animations.forEach(({ tracks, count }, n) => {
    const body = makeBuffer(32 * count, 32);
    const cape = makeBuffer(32 * count, 32);
    for (let i = 0; i < count; i++) sampleFrame(body, cape, i, n === 1);
    const track = tracks[0];
    track.layers[0].pixels = body;
    track.layers.unshift(layer('Scarf', cape));
    track.frames.forEach((frame) => { frame.ms = n ? 100 : 180; });
  });
}
