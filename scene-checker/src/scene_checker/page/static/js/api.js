async function answerOf(response) {
  const answer = await response.json();
  if (!response.ok) {
    throw new Error(answer.detail);
  }

  return answer;
}

export const getScans = async () => answerOf(await fetch('/api/scans'));
export const getScan = async (scan) => answerOf(await fetch(`/api/scan?scan=${scan}`));
export const pictureAddress = (scan, shot, taken) =>
  `/api/picture?scan=${scan}&shot=${shot}&taken=${encodeURIComponent(taken)}`;

export async function send(action, body) {
  return answerOf(await fetch(`/api/${action}`, { method: 'POST', body: JSON.stringify(body) }));
}
