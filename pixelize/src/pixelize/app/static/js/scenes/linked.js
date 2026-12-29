import { isUnsent } from '../linked-doc.js';

// A tab that shows a picture of a scene: { scene, picture, look, changed, base, version, by, work }. `look` names the
// pixels the server last had, and `changed` is when that scene was last looked at.

export const linkToPart = (scene, picture) => ({ scene, picture, look: null, changed: 0, base: null, version: null, by: '', work: null });

export const hasUnsentPart = (doc) => isUnsent(doc, doc.ofScene);

export const showsPart = (doc, scene, picture) => doc.ofScene?.scene === scene && doc.ofScene.picture === picture;
