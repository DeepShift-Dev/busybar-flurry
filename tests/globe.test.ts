// The globe's rules (src/globe.ts), tested away from the bar: `npm test` (Node 24 runs the TypeScript as it is).
import assert from "node:assert/strict";
import { test } from "node:test";
import {
  airborne,
  busy,
  counted,
  countText,
  dayOf,
  doingText,
  pick,
  randomIn,
  chooseSection,
  sinceText,
  strengthAfter,
  type Playing,
} from "../src/globe.ts";

const at = (kind: Playing["kind"], started: number, ms: number, strength = 1): Playing => ({ section: "x", kind, strength, pattern: 0, started, ms });

test("a press within 2.5 s shakes one step harder, up to wild", () => {
  assert.equal(strengthAfter(0, 0, 10000), 1, "the first press ever is gentle");
  assert.equal(strengthAfter(1, 10000, 12000), 2);
  assert.equal(strengthAfter(2, 10000, 12499), 3);
  assert.equal(strengthAfter(3, 10000, 11000), 3, "wild stays wild");
  assert.equal(strengthAfter(3, 10000, 12500), 1, "2.5 s later it starts gentle again");
});

test("snow counts as in the air for the first 70% of a section", () => {
  assert.equal(airborne(null, 0), false);
  assert.equal(airborne(at("idle", 0, 0), 100), false, "the rest loop never is");
  assert.equal(airborne(at("shake", 0, 8000), 5599), true);
  assert.equal(airborne(at("shake", 0, 8000), 5600), false);
  assert.equal(busy(at("shake", 0, 8000), 7999), true);
  assert.equal(busy(at("shake", 0, 8000), 8000), false);
});

test("pick never repeats the last choice when there is another", () => {
  for (let i = 0; i < 50; i += 1) assert.notEqual(pick(["a", "b"], "a", Math.random), "a");
  assert.equal(pick(["a"], "a", Math.random), "a", "one option is used again");
  assert.equal(pick(["a", "b", "c"], undefined, () => 0.9999999), "c", "a random number near 1 stays in range");
});

const SECTIONS = [
  { name: "s1a0", kind: "shake", strength: 1, from: 0, to: 1 },
  { name: "s1b0", kind: "shake", strength: 1, from: 0, to: 2 },
  { name: "s1a1", kind: "shake", strength: 1, from: 1, to: 2 },
  { name: "s2a", kind: "shake", strength: 2, from: -1, to: 1 },
  { name: "s2b", kind: "shake", strength: 2, from: -1, to: 2 },
] as const;

test("a section must start from the snow showing, and settles somewhere else", () => {
  for (let i = 0; i < 30; i += 1) {
    const gentle = chooseSection(SECTIONS, "shake", 1, 0, undefined, Math.random);
    assert.ok(gentle !== null && gentle.from === 0, "a gentle shake from pattern 0 starts from pattern 0");
    const hard = chooseSection(SECTIONS, "shake", 2, 1, undefined, Math.random);
    assert.equal(hard?.name, "s2b", "from pattern 1, the hard shake that settles elsewhere");
  }
  assert.equal(chooseSection(SECTIONS, "shake", 1, 1, undefined, Math.random)?.name, "s1a1");
  assert.equal(chooseSection(SECTIONS, "shake", 1, 2, undefined, Math.random), null, "none fits");
  assert.equal(chooseSection(SECTIONS, "shake", 1, 0, "s1a0", Math.random)?.name, "s1b0", "not the one played last");
});

test("counts start again on a new day", () => {
  const evening = new Date(2026, 11, 3, 23, 59);
  const morning = new Date(2026, 11, 4, 0, 1);
  const one = counted({ total: 4, day: "", today: 0, last: 0 }, evening);
  assert.deepEqual(one, { total: 5, day: "2026-12-03", today: 1, last: evening.getTime() });
  const two = counted(one, evening);
  assert.equal(two.today, 2);
  const three = counted(two, morning);
  assert.equal(three.today, 1);
  assert.equal(three.total, 7);
  assert.equal(countText(two, morning), "0 today, 6 in all", "yesterday's count is not today's");
  assert.equal(dayOf(new Date(2026, 0, 5)), "2026-01-05");
});

test("how long since the last shake reads naturally", () => {
  const now = 10 * 86400000;
  assert.equal(sinceText(0, now), "Not shaken yet");
  assert.equal(sinceText(now - 59000, now), "Shaken just now");
  assert.equal(sinceText(now - 60000, now), "Shaken 1 min ago");
  assert.equal(sinceText(now - 59 * 60000, now), "Shaken 59 min ago");
  assert.equal(sinceText(now - 3600000, now), "Shaken 1 h ago");
  assert.equal(sinceText(now - 86400000, now), "Shaken yesterday");
  assert.equal(sinceText(now - 3 * 86400000, now), "Shaken 3 days ago");
  assert.equal(sinceText(now + 5000, now), "Shaken just now", "a clock set back");
});

test("the back display names what the globe does", () => {
  assert.equal(doingText(at("shake", 0, 1, 1)), "Gentle shake");
  assert.equal(doingText(at("boost", 0, 1, 3)), "Wild shake!");
  assert.equal(doingText(at("arrive", 0, 1, 0)), "Snow settling");
});

test("randomIn stays within its range", () => {
  assert.equal(randomIn([20, 60], () => 0), 20);
  assert.equal(randomIn([20, 60], () => 0.5), 40);
});
