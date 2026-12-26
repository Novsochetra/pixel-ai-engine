export const byId = (id) => document.getElementById(id);

export function pointOn(element, { clientX, clientY }) {
  const { left, top } = element.getBoundingClientRect();

  return { x: clientX - left, y: clientY - top };
}

// Builds an element with its properties and children; text always goes in as text, never as HTML,
// so a picture's file name cannot inject anything.
export function el(tag, props = {}, ...children) {
  const element = document.createElement(tag);
  for (const [name, value] of Object.entries(props)) {
    if (name.startsWith('on')) {
      element.addEventListener(name.slice(2).toLowerCase(), value);
    } else if (name in element && typeof value !== 'string') {
      element[name] = value;
    } else {
      element.setAttribute(name, value);
    }
  }

  element.append(...children.filter((child) => child !== null && child !== undefined));

  return element;
}

export function download(blob, name) {
  const link = el('a', { href: URL.createObjectURL(blob), download: name });
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}

export function icon(name) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  const use = document.createElementNS('http://www.w3.org/2000/svg', 'use');
  svg.setAttribute('class', 'icon');
  use.setAttribute('href', `#${name}`);
  svg.append(use);

  return svg;
}
