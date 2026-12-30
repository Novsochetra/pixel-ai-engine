import { state } from '../store.js';

export function windowInfo() {
  const pictures = state.docs.filter(({ pixels }) => pixels).map(({ id, name }) => ({ id, name }));

  return { protocol: 2, pictures, active: state.activeId };
}
