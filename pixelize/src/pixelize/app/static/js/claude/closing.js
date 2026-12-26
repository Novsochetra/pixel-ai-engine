// An agent tidies up after itself, but a closed picture cannot come back: it closes only what it
// opened, and only when nothing drawn since, by the agent or by the user, would be lost.

export const openedBy = (doc, agent) => (agent ? { by: agent, saved: doc.version } : null);

export function checkCanClose(doc, agent) {
  if (!doc.opened || doc.opened.by !== agent) {
    throw new Error(`You did not open ${doc.name}, so leave it open.`);
  }

  if (doc.opened.saved !== doc.version) {
    throw new Error(`${doc.name} has changes that are not saved. Save it first, or leave it open for the user.`);
  }
}
