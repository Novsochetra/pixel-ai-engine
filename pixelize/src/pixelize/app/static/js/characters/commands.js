import { COMMANDS } from '../claude/commands.js';
import { withPixels } from '../claude/summary.js';
import { inspect, sheet } from './compose.js';
import { attachment, effects } from './effects.js';
import { connect } from './link.js';
import { addAnimation, context, describe, layer } from './model.js';
import { actors, create, persist, ready } from './storage.js';

function target(cmd, write) {
  const actor = actors.find((a) => a.name === cmd.character);
  if (!actor) throw new Error('Choose a character from list_characters.');
  let animation = actor.animations.find((a) => a.name === cmd.animation);
  if (!animation && write && cmd.count) {
    if (cmd.direction && cmd.direction !== 'S') throw new Error('Create this animation facing S first.');
    animation = addAnimation(actor, cmd);
    persist(actor);
  }
  if (!animation) throw new Error('Unknown animation. Specify count to add it.');
  const track = animation.tracks.find((t) => t.direction === (cmd.direction ?? 'S'));
  if (!track) throw new Error('This direction is unavailable.');
  let part = track.layers.find((p) => p.name === (cmd.layer ?? 'Body'));
  if (!part && write && cmd.addLayer) {
    part = layer(cmd.layer);
    track.layers.push(part);
    persist(actor);
  }
  if (!part) throw new Error('Unknown layer. Set addLayer to create it.');
  return context(actor, animation, track, part);
}

async function attach(cmd, select) {
  await ready();
  const ctx = target(cmd, false);
  const previous = ctx.track.effect;
  const { x = 0, y = 0, frame } = cmd;
  if (![x, y].every((v) => Number.isInteger(v) && Math.abs(v) <= 128)
      || !Number.isInteger(frame) || frame < 1 || frame > ctx.animation.count) {
    throw new Error('Use a frame in this strip and offsets between -128 and 128.');
  }
  if (previous && cmd.replace !== true) throw new Error('There is already an attachment on this direction.');
  const effect = await attachment(cmd.effect, ctx.actor.size, { x, y, start: frame - 1 });
  if (ctx.track.effect !== previous) throw new Error('The attachment changed. Inspect the character again.');
  ctx.track.effect = effect;
  persist(ctx.actor);
  select(ctx, frame - 1);
  return { effect: effect.name, frame, composite: sheet(ctx).toDataURL() };
}

export function register(select) {
  COMMANDS.characterEffects = (cmd) => {
    const all = effects(cmd.query);
    return { total: all.length, effects: all.slice(0, 50).map(({ id, group, name }) => ({ id, group, name })) };
  };
  COMMANDS.characterAttach = (cmd) => attach(cmd, select);
  COMMANDS.characterList = async () => {
    await ready();
    return { characters: actors.map(describe) };
  };
  COMMANDS.characterNew = async (cmd) => {
    await ready();
    const actor = create(cmd);
    persist(actor);
    select(context(actor));
    return describe(actor);
  };
  COMMANDS.characterLayer = async (cmd) => {
    await ready();
    const ctx = target(cmd, true);
    const doc = await connect(ctx);
    select(ctx);
    return { ...withPixels(doc), columns: ctx.animation.count };
  };
  COMMANDS.characterPreview = async (cmd) => {
    await ready();
    const ctx = target(cmd, false);
    const { frames, loop, effect } = ctx.track;
    return { frames, loop, effect: effect?.name, checks: inspect(ctx), composite: sheet(ctx).toDataURL() };
  };
}
