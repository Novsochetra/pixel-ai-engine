import { download } from '../dom.js';
import { openSheet } from '../player/sheet.js';
import { exportLoop } from '../studio/actions.js';
import { pngBytes } from './png.js';
import { zip } from '../zip.js';
import { read, sheet } from './compose.js';
import { context } from './model.js';

const text = (name, value) => ({ name, bytes: new TextEncoder().encode(typeof value === 'string' ? value : JSON.stringify(value, null, 2)) });
export function metadata({ actor, animation, track }, key) {
  const { size, pivotX, pivotY, ground } = actor;
  const name = animation.name + '_' + track.direction;
  const frames = track.frames.map((frame, i) => ({
    ...frame, x: i * size, y: 0, w: size, h: size, filename: `${key}_${i + 1}.png`,
  }));
  const { pixels, ...effect } = track.effect ?? {};
  return { name, image: key + '.png', loop: track.loop, pivotX, pivotY, ground, frames, effect: pixels ? effect : null };
}

function aseprite(m) {
  const size = m.frames[0].w;
  return {
    frames: m.frames.map(({ x, y, w, h, filename, ms }) => ({
      filename, frame: { x, y, w, h }, rotated: false, trimmed: false, spriteSourceSize: { x: 0, y: 0, w, h },
      sourceSize: { w, h }, duration: ms,
    })),
    meta: { app: 'Pixelize', image: m.image, format: 'RGBA8888', size: { w: size * m.frames.length, h: size }, scale: '1',
      frameTags: [{ name: m.name, from: 0, to: m.frames.length - 1, direction: 'forward' }] },
  };
}

function unity(m) {
  return { image: m.image, sprites: m.frames.map(({ filename, x, w, h }) => ({
    name: filename.slice(0, -4), rect: { x, y: 0, width: w, height: h }, alignment: 9,
    pivot: { x: m.pivotX / w, y: 1 - m.pivotY / h },
  })) };
}

function godot(m) {
  const blocks = ['[gd_resource type="SpriteFrames" format=3]',
    `[ext_resource type="Texture2D" path="${m.image}" id="1"]`];
  const frames = m.frames.map(({ x, w, h, ms }, i) => {
    const id = 'AtlasTexture_' + i;
    blocks.push(`[sub_resource type="AtlasTexture" id="${id}"]\natlas = ExtResource("1")\nregion = Rect2(${x}, 0, ${w}, ${h})`);
    return `{"duration": ${ms / 100}, "texture": SubResource("${id}")}`;
  });
  const name = JSON.stringify(m.name.replace(/[.:/\\]/g, '_'));
  blocks.push(`[resource]\nanimations = [{"frames": [${frames.join(', ')}], "loop": ${m.loop}, "name": &${name}, "speed": 10.0}]`);
  return blocks.join('\n\n');
}

export async function pack(actor) {
  const files = [];
  const animations = [];
  for (const animation of actor.animations) {
    for (const track of animation.tracks) {
      const ctx = context(actor, animation, track);
      const key = 'strip_' + (animations.length + 1);
      const m = metadata(ctx, key);
      const image = read(sheet(ctx));
      animations.push(m);
      files.push({ name: m.image, bytes: await pngBytes(image) }, text(key + '.aseprite.json', aseprite(m)), text(key + '.unity.json', unity(m)),
        text(key + '.tres', godot(m)));
      for (const f of m.frames) {
        files.push({ name: f.filename, bytes: await pngBytes(image, f.x, f.w) });
      }
    }
  }
  files.push(text('character.json', { name: actor.name, size: actor.size, animations }));
  return new Blob([zip(files)], { type: 'application/zip' });
}

export async function exportCharacter(ctx, format) {
  const { actor, animation, track } = ctx;
  if (format === 'bundle') return download(await pack(structuredClone(actor)), actor.name + '.zip');
  const name = [actor.name, animation.name, track.direction].join('-');
  const canvas = sheet(ctx);
  if (format === 'png') return download(new Blob([await pngBytes(read(canvas))], { type: 'image/png' }), name + '.png');
  const grid = { columns: animation.count, rows: 1, once: !track.loop, keepEmpty: true };
  const values = Object.fromEntries(track.frames.map(({ ms }, i) => ['0:' + i, ms]));
  const doc = { pixels: read(canvas), version: 1, name, frameTiming: { ...grid, values } };
  openSheet(doc, grid);
  return exportLoop(doc, format);
}
