// A zip that stores its files without compressing them: PNGs are compressed already.

const CRC_TABLE = Array.from({ length: 256 }, (_, n) => {
  let value = n;
  for (let bit = 0; bit < 8; bit += 1) {
    value = value & 1 ? 0xedb88320 ^ (value >>> 1) : value >>> 1;
  }

  return value >>> 0;
});

export function crc32(bytes) {
  let crc = 0xffffffff;
  for (const byte of bytes) {
    crc = CRC_TABLE[(crc ^ byte) & 255] ^ (crc >>> 8);
  }

  return (crc ^ 0xffffffff) >>> 0;
}

function header(size, fields) {
  const bytes = new Uint8Array(size);
  const view = new DataView(bytes.buffer);
  for (const [at, value, width] of fields) {
    if (width === 2) {
      view.setUint16(at, value, true);
    } else {
      view.setUint32(at, value, true);
    }
  }

  return bytes;
}

function entry(file, offset) {
  const name = new TextEncoder().encode(file.name);
  const crc = crc32(file.bytes);
  const size = file.bytes.length;
  // Time, date (1 January 1980), CRC, both sizes and the name's length, where the local header has
  // them; the central header has the same fields two bytes further on.
  const common = [[10, 0, 2], [12, 0x21, 2], [14, crc, 4], [18, size, 4], [22, size, 4], [26, name.length, 2]];
  const local = header(30, [[0, 0x04034b50, 4], [4, 20, 2], ...common]);
  const later = common.map(([at, value, width]) => [at + 2, value, width]);
  const central = header(46, [[0, 0x02014b50, 4], [4, 20, 2], [6, 20, 2], ...later, [42, offset, 4]]);

  return { parts: [local, name, file.bytes], central: [central, name], size: 30 + name.length + size };
}

export function zip(files) {
  const parts = [];
  const central = [];
  let offset = 0;
  for (const file of files) {
    const made = entry(file, offset);
    parts.push(...made.parts);
    central.push(...made.central);
    offset += made.size;
  }

  const centralSize = central.reduce((sum, part) => sum + part.length, 0);
  const end = header(22, [[0, 0x06054b50, 4], [8, files.length, 2], [10, files.length, 2], [12, centralSize, 4], [16, offset, 4]]);
  const all = [...parts, ...central, end];
  const bytes = new Uint8Array(all.reduce((sum, part) => sum + part.length, 0));
  let at = 0;
  for (const part of all) {
    bytes.set(part, at);
    at += part.length;
  }

  return bytes;
}
