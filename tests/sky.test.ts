// Night and day (src/sky.ts): OK fades the sky, a press during a fade is kept, and a reset skips the fade.
// Run: npm test
import assert from "node:assert/strict";
import { mock, test } from "node:test";
import { createSky } from "../src/sky.ts";

const FADE_MS = 1000;

function setup(night: boolean) {
  mock.timers.enable({ apis: ["setTimeout"] });
  const state = { changes: 0 };
  const sky = createSky(night, FADE_MS, () => (state.changes += 1));
  return { state, sky };
}

test("the saved sky shows as a loop at once", () => {
  const { sky } = setup(true);
  assert.equal(sky.section, "night");
  assert.equal(sky.fading, false);
  const day = createSky(false, FADE_MS, () => {});
  assert.equal(day.section, "day");
  mock.timers.reset();
});

test("OK fades to the other sky, then rests in its loop as a new element", () => {
  const { sky } = setup(true);
  sky.toggle();
  assert.equal(sky.section, "dawn");
  assert.equal(sky.night, false, "the choice counts at once, for saving and the back display");
  assert.ok(sky.fading);
  const fadeTurn = sky.turn;
  mock.timers.tick(FADE_MS + 100);
  assert.equal(sky.section, "day");
  assert.equal(sky.fading, false);
  assert.ok(sky.turn > fadeTurn);
  sky.toggle();
  assert.equal(sky.section, "dusk");
  mock.timers.tick(FADE_MS + 100);
  assert.equal(sky.section, "night");
  mock.timers.reset();
});

test("a press during a fade is kept: the sky fades back when the fade ends", () => {
  const { sky } = setup(true);
  sky.toggle();
  mock.timers.tick(400);
  sky.toggle();
  assert.equal(sky.night, true);
  assert.equal(sky.section, "dawn", "the fade playing finishes first");
  mock.timers.tick(700);
  assert.equal(sky.section, "dusk");
  mock.timers.tick(FADE_MS + 100);
  assert.equal(sky.section, "night");
  assert.equal(sky.fading, false);
  mock.timers.reset();
});

test("two presses during a fade cancel out", () => {
  const { sky } = setup(false);
  sky.toggle();
  sky.toggle();
  sky.toggle();
  mock.timers.tick(FADE_MS + 100);
  assert.equal(sky.section, "night");
  assert.equal(sky.fading, false);
  mock.timers.reset();
});

test("settle shows the chosen sky's loop at once, as a new element", () => {
  const { sky } = setup(true);
  sky.toggle();
  const turn = sky.turn;
  sky.settle();
  assert.equal(sky.section, "day");
  assert.equal(sky.fading, false);
  assert.ok(sky.turn > turn);
  mock.timers.tick(FADE_MS + 100);
  assert.equal(sky.section, "day", "the fade's timer was dropped");
  sky.close();
  mock.timers.reset();
});

