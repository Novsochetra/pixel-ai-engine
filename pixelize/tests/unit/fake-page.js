// Enough of a page for code that makes a PNG or shows a note, as Node has none.
const element = () => ({
  dataset: {},
  append: () => {},
  replaceChildren: () => {},
  addEventListener: () => {},
  setAttribute: () => {},
  getContext: () => ({ putImageData: () => {} }),
  toDataURL: () => 'data:image/png;base64,',
});

export function fakePage() {
  globalThis.document = { createElement: element, getElementById: element };
  globalThis.ImageData = class {};
}
