// Saving (src/throttle.ts): the first change at once, then at most once an interval, and the rest on leaving.
import assert from "node:assert/strict";
import { test } from "node:test";
import { createThrottle } from "../src/throttle.ts";

const wait = (ms: number): Promise<void> => new Promise((done) => setTimeout(done, ms));

test("the first change is written at once, a burst once more after the interval", async () => {
  let writes = 0;
  const saver = createThrottle(() => (writes += 1), 30);
  saver.touch();
  assert.equal(writes, 1, "at once: an app closed from outside loses nothing");
  saver.touch();
  saver.touch();
  assert.equal(writes, 1);
  await wait(45);
  assert.equal(writes, 2, "the rest of the burst, once");
  await wait(45);
  assert.equal(writes, 2, "nothing changed: nothing written");
  saver.touch();
  assert.equal(writes, 3);
  saver.flush();
});

test("leaving writes what is left, and nothing when nothing is", async () => {
  let writes = 0;
  const saver = createThrottle(() => (writes += 1), 1000);
  saver.touch();
  saver.touch();
  saver.flush();
  assert.equal(writes, 2);
  saver.flush();
  assert.equal(writes, 2);
});
