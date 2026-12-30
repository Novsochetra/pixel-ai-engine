import { crc32 } from '../zip.js';

function number(n) {
  const bytes = new Uint8Array(4);
  new DataView(bytes.buffer).setUint32(0, n);
  return bytes;
}

function chunk(type, bytes) {
  const data = new Uint8Array(bytes.length + 4);
  data.set(new TextEncoder().encode(type));
  data.set(bytes, 4);
  return [number(bytes.length), data, number(crc32(data))];
}

// Use the same RGBA samples for the full strip and its frames. Drawing each crop to
// another canvas can round translucent channel values a second time.
export async function pngBytes({ width, height, data }, left = 0, across = width) {
  const stride = across * 4 + 1;
  const scan = new Uint8Array(stride * height);
  for (let y = 0; y < height; y++) {
    const offset = (width * y + left) * 4;
    scan.set(data.subarray(offset, offset + across * 4), y * stride + 1);
  }
  const stream = new Blob([scan]).stream().pipeThrough(new CompressionStream('deflate'));
  const compressed = new Uint8Array(await new Response(stream).arrayBuffer());
  const header = Uint8Array.of(...number(across), ...number(height), 8, 6, 0, 0, 0);
  const blob = new Blob([Uint8Array.of(137, 80, 78, 71, 13, 10, 26, 10), ...chunk('IHDR', header),
    ...chunk('IDAT', compressed), ...chunk('IEND', new Uint8Array())]);
  return new Uint8Array(await blob.arrayBuffer());
}
