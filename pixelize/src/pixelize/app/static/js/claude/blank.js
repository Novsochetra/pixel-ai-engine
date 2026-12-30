import { openBlank } from '../blank.js';
import { showToast } from '../toast.js';
import { nameOf } from '../work/spot.js';
import { openedBy } from './closing.js';
import { COMMANDS } from './commands.js';
import { withPixels } from './summary.js';

async function blank({ name, width, height, agent }) {
  const doc = await openBlank({ name, width, height });
  doc.opened = openedBy(doc, agent);
  showToast(`${nameOf(agent)} started ${doc.name}`);

  return withPixels(doc);
}

export function listenToBlanks() {
  COMMANDS.blank = blank;
}
