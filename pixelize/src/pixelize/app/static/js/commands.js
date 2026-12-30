import { hasArtBeside } from './agents/switch.js';
import { command, shift } from './key-names.js';
import { canPaste } from './select/actions.js';
import { shownSelection } from './select/selection.js';
import { activeDoc, state } from './store.js';
import { beforeOf } from './work/before.js';

const hasPicture = () => Boolean(activeDoc()?.pixels);
const hasPart = () => Boolean(shownSelection());
const hasFrames = () => Boolean(activeDoc()?.sheet);
const hasBefore = () => hasPicture() && Boolean(beforeOf(activeDoc()));
const many = () => state.docs.filter((doc) => doc.pixels).length > 1;

// Every command once, with where it lives in the menus, its keys and when it can run.
export function menuGroups(actions) {
  return [
    ['File', [
      ['New picture…', '', actions.newPicture],
      ['Open pictures…', `${command}O`, actions.open],
      ['Open as it is…', '', actions.openAsItIs],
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
      ['Select', 'M', () => actions.tool('select')],
      null,
      ['Select all', `${command}A`, actions.selectAll, hasPicture],
      ['Deselect', `${command}D`, actions.deselect, hasPart],
      ['Copy', `${command}C`, actions.copyPart, hasPart],
      ['Cut', `${command}X`, actions.cutPart, hasPart],
      ['Paste', `${command}V`, actions.pastePart, canPaste],
      ['Delete', '⌫', actions.removePart, hasPart],
      ['Flip left to right', `${shift}H`, () => actions.flipPart('horizontal'), hasPart],
      ['Flip top to bottom', `${shift}V`, () => actions.flipPart('vertical'), hasPart],
    ]],
    ['View', [
      ['Pixel art', '1', () => actions.mode('pixel'), hasPicture],
      ['Original', '2', () => actions.mode('original'), hasPicture],
      ['Split', '3', () => actions.mode('split'), hasPicture],
      ['Before the agent, or after', 'C', actions.toggleBefore, hasBefore],
      null,
      ['Zoom in', '+', actions.zoomIn, hasPicture],
      ['Zoom out', '−', actions.zoomOut, hasPicture],
      ['Fit to window', '0', actions.fit, hasPicture],
      null,
      ['Pixel grid', `${command}'`, actions.toggleGrid],
      ['Frames', 'F', actions.toggleFrames, hasPicture],
      ['Repeat as a tile', 'T', actions.toggleTiles, hasPicture],
      ['Light or dark theme', '', actions.switchTheme],
      null,
      ['Previous picture of the agent', '[', actions.previousArt, () => hasArtBeside(-1)],
      ['Next picture of the agent', ']', actions.nextArt, () => hasArtBeside(1)],
      null,
      ['Agents', '', actions.switchAgents],
      ['Tiles', '', actions.switchTilesPage],
      ['Scenes', '', actions.switchScenesPage],
    ]],
    ['Frame', [
      ['Play or pause', 'P', actions.togglePlay, hasFrames],
      ['Previous frame', '←', actions.previousFrame, hasFrames],
      ['Next frame', '→', actions.nextFrame, hasFrames],
      ['Show the frame before', 'O', actions.toggleOnion, hasFrames],
      null,
      ['Add a frame', 'N', actions.addFrame, hasFrames],
      null,
      ['Move the drawing left', `${shift}←`, () => actions.nudgeFrame(-1, 0), hasFrames],
      ['Move the drawing right', `${shift}→`, () => actions.nudgeFrame(1, 0), hasFrames],
      ['Move the drawing up', `${shift}↑`, () => actions.nudgeFrame(0, -1), hasFrames],
      ['Move the drawing down', `${shift}↓`, () => actions.nudgeFrame(0, 1), hasFrames],
    ]],
    ['Image', [
      ['Pixelize again', `${command}↩`, actions.pixelize, () => Boolean(activeDoc()) && !activeDoc().ofSet && !state.busy],
      ['Pixelize all pictures', '', actions.pixelizeAll, () => state.docs.length > 1 && !state.busy],
      null,
      ['Replace colour…', '', actions.replaceColour, hasPicture],
      ['Use this palette for all', '', actions.sharePalette, many],
    ]],
  ];
}
