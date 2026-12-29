export async function answer(reply) {
  const body = await reply.json().catch(() => null);
  if (!reply.ok) {
    throw new Error(body?.detail ?? `The server answered ${reply.status}.`);
  }

  return body;
}

export const loadOptions = () => fetch('/api/options').then(answer);

// The picture is the whole body and the settings go in the address, so nothing needs a form library.
export function pixelizeFile(file, settings) {
  const query = new URLSearchParams({
    palette: settings.palette,
    colours: String(settings.colours),
    free: String(settings.free ?? 0),
    width: settings.width,
    background: settings.background,
  });

  return fetch(`/api/pixelize?${query}`, { method: 'POST', body: file }).then(answer);
}
