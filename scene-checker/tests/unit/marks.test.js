import assert from 'node:assert/strict';
import { test } from 'node:test';
import { afterThis, countWords, factsOf, openIn, shownMarks, stepFrom } from '../../src/scene_checker/page/static/js/marks.js';

const mark = (id, more = {}) => ({ id, zone: 'a', x: 0, state: 'open', sure: 'low', foundBy: 'code', fault: 'gap', ...more });
const marks = [
  mark('far', { x: 90 }),
  mark('near', { x: 10 }),
  mark('sure', { x: 50, sure: 'high' }),
  mark('mine', { x: 70, foundBy: 'user' }),
  mark('done', { state: 'fine' }),
  mark('elsewhere', { zone: 'b' }),
];

test("the user's own come first, then the sure ones, then left to right", () => {
  assert.deepEqual(shownMarks(marks, 'a', 'open').map(({ id }) => id), ['mine', 'sure', 'near', 'far']);
});

test('settled marks have a list of their own', () => {
  assert.deepEqual(shownMarks(marks, 'a', 'done').map(({ id }) => id), ['done']);
  assert.equal(openIn(marks, 'a'), 4);
});

test('after a mark is settled the next one is chosen', () => {
  assert.equal(afterThis(marks, 'near').id, 'sure');
  assert.equal(afterThis(marks, 'elsewhere').id, 'done');
  assert.equal(afterThis([marks[0]], 'far'), null);
});

test('the arrow keys go round the list', () => {
  assert.equal(stepFrom(marks, null, 1).id, 'far');
  assert.equal(stepFrom(marks, 'elsewhere', 1).id, 'far');
  assert.equal(stepFrom(marks, 'far', -1).id, 'elsewhere');
  assert.equal(stepFrom([], null, 1), null);
});

test('a row says in plain words what it is', () => {
  assert.equal(factsOf(mark('one', { fault: 'slant-cut' })), 'Slanted cut, found by code, not sure');
  assert.equal(factsOf(mark('one', { fault: 'new-kind', sure: 'high', foundBy: 'eyes' })), 'New kind, found by eyes');
  assert.equal(factsOf(mark('one', { foundBy: 'user', state: 'fixed' })), 'your circle · fixed');
  assert.equal(countWords(1, 'open'), '1 spot to look at');
});
