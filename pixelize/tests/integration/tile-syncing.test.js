import assert from 'node:assert/strict';
import { beforeEach, describe, it } from 'node:test';
import { fakePage } from '../unit/fake-page.js';

fakePage();
const { createHistory } = await import('../../src/pixelize/app/static/js/history.js');
const { stepDoc, remember, touched } = await import('../../src/pixelize/app/static/js/changes.js');
const { linkTo } = await import('../../src/pixelize/app/static/js/tiles/linked.js');
const { fetchInTurn, sendFor, sendInTurn } = await import('../../src/pixelize/app/static/js/tiles/syncing.js');

const WIDE = 8;
const RED = [255, 0, 0, 255];
const BLUE = [0, 0, 255, 255];

const GREY = [90, 90, 90, 255];

const plain = () => new Uint8ClampedArray(Array(WIDE).fill(GREY).flat());

const paint = (data, at, colour) => data.set(colour, at * 4);

const colourAt = (doc, at) => [...doc.pixels.data.slice(at * 4, at * 4 + 4)];

// A set with one picture, where pixels 0 to 3 and 4 to 7 are the same tile laid twice.
function tileServer() {
  const server = { data: plain(), set: { number: 7, edition: 1, drawn: 1 }, sent: [], refusal: null };
  server.draw = (at, colour) => {
    [at % 4, (at % 4) + 4].forEach((place) => paint(server.data, place, colour));
    server.set = { ...server.set, drawn: server.set.drawn + 1 };
  };

  globalThis.fetch = async (_, { body }) => {
    const given = JSON.parse(body);
    server.sent.push(given);
    if (server.refusal) {
      return { ok: false, status: 409, json: async () => ({ detail: server.refusal }) };
    }

    given.pixels.forEach(([x, , hex]) => server.draw(x, [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16)).concat(255)));

    return { ok: true, json: async () => ({ ...server.set, missed: false }) };
  };

  globalThis.Image = class {
    naturalWidth = WIDE;
    naturalHeight = 1;
    decode = async () => {};
  };

  const context = { drawImage: () => {}, getImageData: () => ({ data: server.data.slice() }), putImageData: () => {} };
  globalThis.document.createElement = () => ({ dataset: {}, append: () => {}, addEventListener: () => {}, setAttribute: () => {}, getContext: () => context });

  return server;
}

const openDoc = (server) => {
  const pixels = () => ({ width: WIDE, height: 1, data: server.data.slice() });

  return { name: 'Bank', pixels: pixels(), history: createHistory(), version: 0, view: {}, ofSet: { ...linkTo(7, 'kit'), edition: 1, drawn: 1, base: pixels(), version: 0 } };
};

function draw(doc, at, colour) {
  remember(doc);
  doc.pixels = { ...doc.pixels, data: doc.pixels.data.slice() };
  paint(doc.pixels.data, at, colour);
  touched(doc);
}

describe('a tile picture in the editor', () => {
  let server;
  let doc;
  beforeEach(() => {
    server = tileServer();
    doc = openDoc(server);
  });

  it('sends a stroke, and shows it on every copy of the tile', async () => {
    draw(doc, 1, RED);
    await sendInTurn(doc);

    assert.deepEqual(server.sent.map(({ pixels }) => pixels), [[[1, 0, '#ff0000']]]);
    assert.deepEqual(colourAt(doc, 5), RED);
  });

  it('undoes a stroke on every copy, and leaves what an agent drew meanwhile', async () => {
    draw(doc, 1, RED);
    await sendInTurn(doc);
    server.draw(2, BLUE);
    await fetchInTurn(doc, server.set);
    stepDoc(doc, 'undo');
    await sendInTurn(doc);

    assert.deepEqual([colourAt(doc, 1), colourAt(doc, 5)], [GREY, GREY]);
    assert.deepEqual([colourAt(doc, 2), colourAt(doc, 6)], [BLUE, BLUE]);
  });

  it('keeps a stroke drawn while the news of another came', async () => {
    server.draw(2, BLUE);
    draw(doc, 1, RED);
    await fetchInTurn(doc, server.set);
    await sendInTurn(doc);

    assert.deepEqual([colourAt(doc, 1), colourAt(doc, 2), colourAt(doc, 5)], [RED, BLUE, RED]);
  });

  it('takes a refused stroke away, and tells the agent that drew it', async () => {
    server.refusal = 'Bank belongs to Another.';
    draw(doc, 1, RED);

    await assert.rejects(sendFor(doc, 'Tile maker'), /belongs to Another/);
    assert.deepEqual(colourAt(doc, 1), GREY);
    assert.equal(server.sent[0].by, 'Tile maker');
  });
});
