import { goToMark, middlePoint } from './camera.js';
import { field, openForm } from '../dialog.js';
import { byNumber } from './facts.js';
import { model } from './model.js';
import { edit } from './requests.js';

// Zones are names at places along the scene. They hold nothing: they help one find the way.

const nameField = (value) => field('Name', { type: 'text', name: 'name', value, required: true, maxlength: '80', placeholder: 'Zone 1' });

const addMark = () => {
  const { x } = middlePoint();
  openForm({ title: 'New zone', words: 'Its line starts in the middle of what you see. Drag its name to move it.', fields: [nameField(`Zone ${model.scene.marks.length + 1}`)],
    go: 'Add zone', onGo: (form) => edit([{ do: 'mark', name: form.get('name'), x }]) });
};

export function openMark(id) {
  const { name } = byNumber(model.scene.marks, id);
  openForm({ title: 'Zone', fields: [nameField(name)], go: 'Save', onGo: (form) => edit([{ do: 'mark', mark: id, name: form.get('name') }]),
    remove: { title: 'Remove', run: () => edit([{ do: 'remove_mark', mark: id }]) } });
}

export function zoneEntries() {
  const marks = [...model.scene.marks].sort((one, other) => one.x - other.x);

  return [
    ...marks.map((mark) => ({ title: mark.name, note: `x ${mark.x}`, run: () => goToMark(mark) })),
    ...(marks.length ? [null] : []),
    { title: 'Add a zone here…', run: addMark },
  ];
}
