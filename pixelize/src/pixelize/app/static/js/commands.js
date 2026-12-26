import { activeDoc, state } from './store.js';

const isMac = /Mac|iPhone|iPad/.test(navigator.platform);
const command = isMac ? '⌘' : 'Ctrl+';
const shift = isMac ? '⇧' : 'Shift+';

const hasPicture = () => Boolean(activeDoc()?.pixels);
const many = () => state.docs.filter((doc) => doc.pixels).length > 1;

// Every command once, with where it lives in the menus, its keys and when it can run.
export function menuGroups(actions) {
  return [
    ['File', [
      ['Open pictures…', `${command}O`, actions.open],
      null,
      ['Export PNG', `${command}E`, actions.export, hasPicture],
      ['Export all as ZIP', `${shift}${command}E`, actions.exportAll, () => state.docs.some((doc) => doc.pixels)],
      null,
      ['Close picture', '', actions.close, () => Boolean(activeDoc())],
    ]],
    ['Edit', [
      ['Undo', `${command}Z`, actions.undo, () => hasPicture() && activeDoc().history.canUndo()],
      ['Redo', `${shift}${command}Z`, actions.redo, () => hasPicture() && activeDoc().history.canRedo()],
      null,
      ['Pencil', 'B', () => actions.tool('pencil')],
      ['Eraser', 'E', () => actions.tool('eraser')],
      ['Fill', 'G', () => actions.tool('fill')],
      ['Pick a colour', 'I', () => actions.tool('picker')],
      ['Move the view', 'H', () => actions.tool('hand')],
    ]],
    ['View', [
      ['Pixel art', '1', () => actions.mode('pixel'), hasPicture],
      ['Original', '2', () => actions.mode('original'), hasPicture],
      ['Split', '3', () => actions.mode('split'), hasPicture],
      null,
      ['Zoom in', '+', actions.zoomIn, hasPicture],
      ['Zoom out', '−', actions.zoomOut, hasPicture],
      ['Fit to window', '0', actions.fit, hasPicture],
      null,
      ['Pixel grid', `${command}'`, actions.toggleGrid],
      ['Light or dark theme', '', actions.switchTheme],
      ['Agents', '', actions.switchAgents],
    ]],
    ['Image', [
      ['Pixelize again', `${command}↩`, actions.pixelize, () => Boolean(activeDoc()) && !state.busy],
      ['Pixelize all pictures', '', actions.pixelizeAll, () => state.docs.length > 1 && !state.busy],
      null,
      ['Replace colour…', '', actions.replaceColour, hasPicture],
      ['Use this palette for all', '', actions.sharePalette, many],
    ]],
  ];
}
