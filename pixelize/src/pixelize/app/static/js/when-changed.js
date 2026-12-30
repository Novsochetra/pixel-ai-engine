const shown = new Map();

export function renderWhenChanged(name, signature, render) {
  if (shown.get(name) !== signature) {
    shown.set(name, signature);
    render();
  }
}
