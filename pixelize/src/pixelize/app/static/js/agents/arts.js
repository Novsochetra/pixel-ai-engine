// The pictures of the agent a tab came from, to go from one to the next in the editor.

const nameOfAgent = (doc) => doc?.live?.agent ?? doc?.from ?? doc?.opened?.by;

export const agentOf = (doc, agents) => agents.find(({ name }) => name === nameOfAgent(doc)) ?? null;

// By number, so a picture keeps its place in the row while the agent goes from one to another.
export const artsOf = (agent) => agent.arts.filter(({ width }) => width).sort((one, other) => one.id - other.id);

// The art just chosen, while its picture still loads.
export const artNameOf = (doc) => doc.live?.art ?? doc.name;

export function artBeside(doc, agents, by) {
  const agent = agentOf(doc, agents);
  const arts = agent ? artsOf(agent) : [];
  const index = arts.findIndex(({ name }) => name === artNameOf(doc));

  return index < 0 ? null : (arts[index + by] ?? null);
}
