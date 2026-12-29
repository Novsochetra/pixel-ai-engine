// Moving pictures between files, the server's PNGs and the pixel buffers the tools change.

function canvasOf(width, height) {
  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;

  return canvas;
}

export async function bufferFromUrl(url) {
  const image = new Image();
  // Chrome keeps plain pictures waiting while other requests are held open.
  image.fetchPriority = 'high';
  image.src = url;
  await image.decode();
  const canvas = canvasOf(image.naturalWidth, image.naturalHeight);
  const context = canvas.getContext('2d');
  context.drawImage(image, 0, 0);
  const { data } = context.getImageData(0, 0, canvas.width, canvas.height);

  return { width: canvas.width, height: canvas.height, data };
}

export function layerOf(buffer) {
  const canvas = canvasOf(buffer.width, buffer.height);
  refreshLayer(canvas, buffer, { x: 0, y: 0, width: buffer.width, height: buffer.height });

  return canvas;
}

// A stroke changes only what is shown; making the whole layer again took 90 ms on a boss's sheet.
export function refreshLayer(layer, buffer, { x, y, width, height }) {
  const pixels = new ImageData(buffer.data, buffer.width, buffer.height);
  layer.getContext('2d').putImageData(pixels, 0, 0, x, y, width, height);
}

export const pngBlob = (buffer) =>
  new Promise((resolve) => layerOf(buffer).toBlob(resolve, 'image/png'));

export const pngUrl = (buffer) => layerOf(buffer).toDataURL('image/png');
