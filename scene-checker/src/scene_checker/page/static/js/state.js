export const state = {
  scans: [],
  scan: 0,
  data: null,
  zone: null,
  kind: 'full',
  shown: 'open',
  chosen: null,
  view: { left: 0, top: 0, zoom: 1 },
  whole: true,
  circling: false,
  circle: null,
};

export const zoneNow = () => state.data.zones.find((zone) => zone.id === state.zone);

export const kindsHere = () =>
  ['full', 'plain', 'ground'].filter((kind) =>
    state.data.shots.some((shot) => shot.zone === state.zone && shot.kind === kind),
  );
