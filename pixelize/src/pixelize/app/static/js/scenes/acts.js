import { boxAround, boxOf, byNumber, chosenLayers } from './facts.js';
import { model, scenesChanged, select } from './model.js';
import { edit, step } from './requests.js';

// What the buttons and keys do with the chosen layers.

const chosen = () => [...model.selected];

export const act = (name, more = {}) => model.selected.size > 0 && edit([{ do: name, layers: chosen(), ...more }]);

export const lay = (to) => () => act('order', { to });

// Right beside itself, so pressing again and again lays a row of the same piece.
export function copyBeside() {
  const around = boxAround(chosenLayers(model.scene, model.selected).map((layer) => boxOf(model.scene, layer)));
  if (around) {
    edit([{ do: 'copy', layers: chosen(), by: [around.right - around.left, 0] }], { selectMade: true });
  }
}

export function mirror() {
  const layers = chosenLayers(model.scene, model.selected);
  const edits = [true, false].map((mirrored) => ({ do: 'set', layers: layers.filter(({ is_mirrored: isMirrored }) => isMirrored !== mirrored).map(({ id }) => id), mirrored }));
  edit(edits.filter((each) => each.layers.length));
}

const chosenGroups = () => model.scene.groups.filter(({ id }) => model.selected.has(id)).map(({ id }) => id);

export const isGroupChosen = () => Boolean(model.scene) && chosenGroups().length > 0;

export function groupOrUngroup() {
  const groups = chosenGroups();
  if (groups.length) {
    edit([{ do: 'ungroup', layers: groups }]);
  } else if (model.selected.size) {
    edit([{ do: 'group', layers: chosen(), name: `Group ${model.scene.groups.length + 1}` }], { selectMade: true });
  }
}

export const removeChosen = () => act('remove');

export function toggle(row, field) {
  const [name] = field.split('is_').slice(-1);

  return edit([{ do: 'set', layers: [row.id], [name]: !row[field] }]);
}

export const selectAll = () => select(model.scene.layers.filter(({ is_locked: isLocked, is_hidden: isHidden }) => !isLocked && !isHidden).map(({ id }) => id));

export const undo = () => step('undo');
export const redo = () => step('redo');

// Takes back an agent's last step without touching what others did.
export const takeBackEntries = () => model.scene.steps.others.map((name) => ({ title: `Take back the last change of ${name}`, run: () => step('undo', name) }));

export const pickTool = (tool) => () => scenesChanged({ tool, draft: null });

export function rename(id, name) {
  const row = byNumber([...model.scene.layers, ...model.scene.groups], id);
  if (name.trim() && row?.name !== name.trim()) {
    edit([{ do: 'set', layers: [id], name: name.trim() }]);
  }
}

