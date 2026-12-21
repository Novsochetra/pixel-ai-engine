// Moving pictures between files, the server's PNGs and the pixel buffers the tools change.

function canvasOf(width, height) {
  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;

  return canvas;
}

export async function bufferFromUrl(url) {
  const image = new Image();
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
  const pixels = new ImageData(new Uint8ClampedArray(buffer.data), buffer.width, buffer.height);
  canvas.getContext('2d').putImageData(pixels, 0, 0);

  return canvas;
}

export const pngBlob = (buffer) =>
  new Promise((resolve) => layerOf(buffer).toBlob(resolve, 'image/png'));

export const pngUrl = (buffer) => layerOf(buffer).toDataURL('image/png');
