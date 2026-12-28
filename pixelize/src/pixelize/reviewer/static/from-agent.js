import { COMMANDS, docOf } from '/js/claude/commands.js';
import { rectOf } from '/js/select/part.js';
import { showToast } from '/js/toast.js';
import { startBefore } from '/js/work/before.js';
import { nameOf, showSpot } from '/js/work/spot.js';
import { recordOf, setFound, sizeOf } from './records.js';

const countText = ({ length }) => (length === 0 ? 'nothing to fix' : `${length} to fix`);

// An agent had its art reviewed: the user sees the same marks as the agent, and what it then changes.
function reviewed(command) {
  const doc = docOf(command);
  const { places, keep, cents, by, agent } = command;
  const { isBusy, fixing } = recordOf(doc);
  if (!isBusy && !fixing) {
    const area = rectOf(command.area);
    setFound(doc, { places, keep, cents, by, area, size: sizeOf(doc) });
    startBefore(doc);
    showSpot(doc, { who: nameOf(agent), does: `had this reviewed: ${countText(places)}`, area });
    showToast(`${nameOf(agent)} had ${doc.name} reviewed: ${countText(places)}`);
  }

  return { picture: doc.id, name: doc.name };
}

export function listenToAgentReviews() {
  COMMANDS.reviewed = reviewed;
}
