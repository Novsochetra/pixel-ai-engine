export function instructions(doc) {
  const round = doc.rounds?.at(-1);
  return {
    silhouetteLocked: Boolean(doc.character?.silhouette),
    layerLocked: Boolean(doc.character?.locked),
    locks: doc.locks ?? [],
    palette: doc.allowed ?? null,
    round: doc.rounds?.length ?? 0,
    feedback: round?.note ?? '',
    reference: doc.reference?.name ?? null,
  };
}
