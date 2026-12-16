export const fileName = (name, scale) => `${name}-pixel${scale > 1 ? `-x${scale}` : ''}.png`;

// Two pictures with the same name would overwrite each other in the zip, so later ones are numbered.
export function exportNames(names, scale) {
  const seen = new Map();

  return names.map((name) => {
    const file = fileName(name, scale);
    const count = (seen.get(file) ?? 0) + 1;
    seen.set(file, count);

    return count === 1 ? file : file.replace(/\.png$/, `-${count}.png`);
  });
}
