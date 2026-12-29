import { sendSceneFor } from '../scenes/syncing.js';
import { sendFor } from '../tiles/syncing.js';

// To the tile set or the scene the picture belongs to, before the agent hears that it is done.
export async function sendLinked(doc, agent) {
  await sendFor(doc, agent);
  await sendSceneFor(doc, agent);
}
