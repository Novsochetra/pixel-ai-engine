import { centred } from '../view.js';
import { stageBox } from './camera.js';

// The game's screen as large as the stage allows, under the row of buttons that moves it.

const CONTROLS = 56;

export const screenAt = (scene, at) => ({ left: at, top: scene.frame_y, right: at + scene.frame_width, bottom: scene.frame_y + scene.frame_height });

// A pixel of the art covers whole pixels of the display, so it stays sharp in more sizes than whole zooms give.
export function sharpZoom(scene, { width, height }, ratio) {
  const room = Math.min(width / scene.frame_width, height / scene.frame_height) * ratio;

  return (room >= 1 ? Math.floor(room) : room) / ratio;
}

export function screenView(scene, at) {
  const { width, height } = stageBox();
  const box = { width, height: Math.max(1, height - CONTROLS) };
  const zoom = sharpZoom(scene, box, window.devicePixelRatio || 1);
  const { x, y } = centred(scene.frame_width, scene.frame_height, box.width, box.height, zoom);

  return { zoom, x: x - at * zoom, y: y + CONTROLS - scene.frame_y * zoom };
}
