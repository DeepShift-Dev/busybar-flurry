// What each control means (src/input.ts), tested away from the bar: `npm test`.
import assert from "node:assert/strict";
import { test } from "node:test";
import { decode } from "../src/input.ts";

test("Start and OK count the moment they go down", () => {
  assert.deepEqual(decode({ key: "start", action: "press" }), { kind: "shake" });
  assert.deepEqual(decode({ key: "ok", action: "press" }), { kind: "sky" });
  assert.equal(decode({ key: "start", action: "short" }), null, "not a second time on release");
  assert.equal(decode({ key: "ok", action: "release" }), null);
});

test("the wheel turns one scene per click, either way", () => {
  assert.deepEqual(decode({ key: "encoder", action: "clockwise", delta: 1 }), { kind: "turn", by: 1 });
  assert.deepEqual(decode({ key: "encoder", action: "counterclockwise", delta: -1 }), { kind: "turn", by: -1 });
  assert.equal(decode({ key: "encoder", action: "clockwise", delta: 0 }), null);
});

test("Back leaves on a short or a held press, once", () => {
  assert.deepEqual(decode({ key: "back", action: "short" }), { kind: "leave" });
  assert.deepEqual(decode({ key: "back", action: "long" }), { kind: "leave" });
  assert.equal(decode({ key: "back", action: "press" }), null);
  assert.equal(decode({ key: "back", action: "repeat" }), null);
});
