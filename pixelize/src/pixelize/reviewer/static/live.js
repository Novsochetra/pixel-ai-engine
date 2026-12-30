import { between, isStill, rest } from '/js/work/reveal.js';

// Shows what Claude draws while Claude still writes it. `put(before, after)` brings a change into the
// picture, and `draw(buffer, steps)` gives the picture with the steps on it. Only the whole answer
// counts, so what was shown too early can be put back.

export function startLive(own, { put, draw: drawOn }) {
  const live = { shown: own, isOver: false, isWrong: false, waiting: 0, work: Promise.resolve() };

  const show = (next) => {
    put(live.shown, next);
    live.shown = next;
  };

  async function walkTo(target) {
    // With more strokes waiting already, this one shows at once.
    for (const next of between(live.shown, target, { isAtOnce: isStill() || live.waiting > 1 })) {
      if (live.isOver) {
        return;
      }

      show(next);
      await rest();
    }
  }

  // What is wrong in a step is told once the whole answer is there; until then nothing more is shown.
  async function draw(steps) {
    let target;
    try {
      target = live.isWrong ? live.shown : drawOn(live.shown, steps);
    } catch {
      live.isWrong = true;

      return;
    }

    await walkTo(target);
  }

  const next = (work) => {
    live.waiting += 1;
    live.work = live.work.then(work).finally(() => { live.waiting -= 1; });
    live.work.catch(() => {});

    return live.work;
  };

  return {
    draw: (steps) => { next(() => draw(steps)); },
    end: (target) => next(() => walkTo(target)),
    putBack: () => {
      live.isOver = true;
      show(own);
    },
  };
}
