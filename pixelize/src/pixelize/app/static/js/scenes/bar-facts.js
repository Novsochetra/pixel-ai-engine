import { command, option, shift } from '../key-names.js';
import { copyBeside, groupOrUngroup, isGroupChosen, lay, mirror, pickTool, redo, removeChosen, undo } from './acts.js';
import { chooseToAdd, chooseToSwap } from './adding.js';
import { openPicked } from './editing.js';
import { chosenLayers } from './facts.js';
import { model, scenesChanged } from './model.js';
import { edit } from './requests.js';
import { toggleScroll } from './scroll-view.js';

// Every button of the bar once: its picture, its name, its key, what it does, and when it can.

const hasChosen = () => model.selected.size > 0;
const first = () => model.scene && chosenLayers(model.scene, model.selected).at(-1);
const tool = (name) => ({ run: pickTool(name), isOn: () => model.tool === name });
const showSide = (side) => () => scenesChanged({ side, isSideShown: model.side !== side || !model.isSideShown });

export const toggleScreen = () => edit([{ do: 'canvas', frame_shown: !model.scene.is_frame_shown }]);

export const GROUPS = [
  ['Tools', [
    { id: 'point', icon: 'i-point', name: 'Select and move', key: 'V', words: `Press a picture to choose it, and drag it. ${option}drag makes a copy. ${shift}press chooses more.`, ...tool('point') },
    { id: 'hand', icon: 'i-hand', name: 'Move the view', key: 'H', words: 'Drag to look around. Holding Space does it too. The wheel zooms.', ...tool('hand') },
    { id: 'note', icon: 'i-note', name: 'Mark a bad spot', key: 'N', words: 'Drag a box round it and say what looks wrong. Agents read it.', ...tool('note') },
  ]],
  ['Add', [
    { id: 'add', icon: 'i-add', name: 'Add pictures', key: 'A', words: 'Each picture becomes a layer in front. You can also drop or paste them here.', run: chooseToAdd },
  ]],
  ['Steps', [
    { id: 'undo', icon: 'i-undo', name: 'Undo', key: `${command}Z`, words: 'Takes back your last change. What others did stays.', run: undo, can: () => model.scene?.steps.can_undo },
    { id: 'redo', icon: 'i-redo', name: 'Redo', key: `${shift}${command}Z`, words: 'Brings back what you took back.', run: redo, can: () => model.scene?.steps.can_redo },
  ]],
  ['Order', [
    { id: 'front', icon: 'i-front', name: 'Bring to front', key: `${shift}]`, words: 'In front of everything.', run: lay('front'), can: hasChosen },
    { id: 'forward', icon: 'i-forward', name: 'Bring forward', key: ']', words: 'In front of the next picture it touches.', run: lay('forward'), can: hasChosen },
    { id: 'backward', icon: 'i-backward', name: 'Send backward', key: '[', words: 'Behind the next picture it touches.', run: lay('backward'), can: hasChosen },
    { id: 'back', icon: 'i-back', name: 'Send to back', key: `${shift}[`, words: 'Behind everything.', run: lay('back'), can: hasChosen },
  ]],
  ['Chosen layers', [
    { id: 'pixels', icon: 'i-pencil', name: 'Edit pixels', key: 'E', words: 'Opens this picture in the editor. What you draw shows here at once. A double press does it too.', run: () => openPicked(first()), can: () => Boolean(first()) },
    { id: 'swap', icon: 'i-swap', name: 'Swap the picture', key: 'R', words: 'Shows another picture at the same place, on the same foot.', run: chooseToSwap, can: hasChosen },
    { id: 'copy', icon: 'i-copy', name: 'Copy beside', key: `${command}D`, words: 'Lays a copy right next to it. Press again for a whole row.', run: copyBeside, can: hasChosen },
    { id: 'mirror', icon: 'i-flip-x', name: 'Mirror', key: 'M', words: 'Turns it left to right.', run: mirror, can: hasChosen },
    { id: 'group', icon: 'i-group', name: () => (isGroupChosen() ? 'Ungroup' : 'Group'), key: `${command}G`, words: 'A group moves, hides and locks as one.', run: groupOrUngroup, can: hasChosen, isOn: isGroupChosen },
    { id: 'remove', icon: 'i-delete', name: 'Delete', key: '⌫', words: 'Takes the layer away. Undo brings it back.', run: removeChosen, can: hasChosen },
  ]],
];

export const END = [
  { id: 'scroll', icon: 'i-play', name: 'Scroll view', key: 'P', words: 'See it as in the game: drag the screen along, and each layer moves by its own speed.', run: toggleScroll, isOn: () => model.scroll },
  { id: 'screen', icon: 'i-screen', name: 'Game screen', key: 'S', words: 'What the player sees at once. Drag its name to move it.', run: toggleScreen, isOn: () => model.scene?.is_frame_shown },
  { id: 'notes', icon: 'i-notes', name: 'Notes', key: 'O', words: 'Bad spots that you, agents or the reviewer marked.', run: showSide('notes'), isOn: () => model.isSideShown && model.side === 'notes', count: () => model.scene?.notes.filter(({ is_done: isDone }) => !isDone).length },
  { id: 'layers', icon: 'i-layers', name: 'Layers', key: 'L', words: 'Every picture, from the front to the back.', run: showSide('layers'), isOn: () => model.isSideShown && model.side === 'layers' },
];

export const EVERY = [...GROUPS.flatMap(([, buttons]) => buttons), ...END];
