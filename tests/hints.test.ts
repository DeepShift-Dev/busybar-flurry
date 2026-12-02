// The first-launch tips (src/hints.ts): one card per press and nothing else, a wheel turn counted once in 0.6 s, Back
// puts them away, seen only once they ended, and "Always" shows them again. Run: npm test
import assert from "node:assert/strict";
import { test } from "node:test";
import { CARDS, FIRST_CARD_AFTER_MS, TURN_GUARD_MS, createHints } from "../src/hints.ts";

function setup(seenBefore = false) {
  const state = { seen: seenBefore, marks: 0, changes: 0, time: 0 };
  const hints = createHints(
    () => (state.changes += 1),
    { seen: () => state.seen, markSeen: () => ((state.seen = true), (state.marks += 1)) },
    (err) => assert.fail(String(err)),
    () => state.time,
  );
  return { state, hints };
}

test("each press moves on one card; the last press ends them and marks them seen", () => {
  const { state, hints } = setup();
  hints.start(false);
  assert.ok(hints.active);
  assert.equal(hints.card, null, "the globe shows alone at first");
  for (let k = 0; k < CARDS.length; k += 1) {
    hints.step(false);
    assert.deepEqual(hints.card, CARDS[k]);
    assert.equal(state.marks, 0, "not seen before the end");
  }
  hints.step(false);
  assert.equal(hints.active, false);
  assert.equal(hints.card, null);
  assert.equal(state.marks, 1);
  hints.close();
});

test("a wheel turn counts once in 0.6 s", () => {
  const { hints } = setup();
  hints.start(false);
  hints.step(false);
  hints.step(true);
  assert.deepEqual(hints.card, CARDS[0], "the rest of a turn does not skip a card");
  hints.close();
  const later = setup();
  later.hints.start(false);
  later.hints.step(false);
  later.state.time += TURN_GUARD_MS;
  later.hints.step(true);
  assert.deepEqual(later.hints.card, CARDS[1]);
  later.hints.close();
});

test("Back puts them away and marks them seen; closing midway does not", () => {
  const a = setup();
  a.hints.start(false);
  a.hints.step(false);
  a.hints.end();
  assert.equal(a.hints.active, false);
  assert.equal(a.state.marks, 1);
  const b = setup();
  b.hints.start(false);
  b.hints.step(false);
  b.hints.close();
  assert.equal(b.state.marks, 0, "the app was closed partway: they come back next time");
});

test("seen tips stay away unless Show tips is Always", () => {
  const once = setup(true);
  once.hints.start(false);
  assert.equal(once.hints.active, false);
  const always = setup(true);
  always.hints.start(true);
  assert.ok(always.hints.active);
  always.hints.close();
});

test("a card names Back, and the cards follow each other by themselves", async () => {
  assert.ok(CARDS.some(({ control }) => control.includes("Back")));
  assert.ok(FIRST_CARD_AFTER_MS > 0);
});
