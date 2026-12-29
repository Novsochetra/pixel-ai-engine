const loading = new Map();
const KEPT = 40;

// One picture for all who draw it, loaded once.
export function pictureAt(address) {
  if (!loading.has(address)) {
    const image = new Image();
    image.src = address;
    loading.set(address, image.decode().then(() => image));
    loading.get(address).catch(() => loading.delete(address));
    if (loading.size > KEPT) {
      loading.delete(loading.keys().next().value);
    }
  }

  return loading.get(address);
}
