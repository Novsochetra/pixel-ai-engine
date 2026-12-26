// What Claude sends comes from outside the editor, so each value is checked, and a wrong one says
// what to send instead.

export function whole(values, count, name) {
  if (!Array.isArray(values) || values.length !== count || !values.every(Number.isInteger)) {
    throw new Error(`"${name}" needs ${count} whole numbers`);
  }

  return values;
}

export function oneOf(value, choices, name) {
  if (!choices.includes(value)) {
    throw new Error(`"${name}" is one of ${choices.join(', ')}`);
  }

  return value;
}
