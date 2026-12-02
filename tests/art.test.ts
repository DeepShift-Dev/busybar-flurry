// Every animation the app names is in src/animations and not empty: an empty file reached the bar once and it showed
// a file error instead of the scene (Nov 30). Run: npm test
import assert from "node:assert/strict";
import { statSync } from "node:fs";
import { test } from "node:test";
import { SCENES } from "../src/art.ts";

const size = (name: string): number => {
  try {
    return statSync(new URL(`../src/animations/${name}.anim`, import.meta.url)).size;
  } catch {
    return 0;
  }
};

test("every scene's files, and the moves, are there and not empty", () => {
  const names = SCENES.flatMap((s) => [s.id, `${s.id}_sky`, `${s.id}_drift`, `${s.id}_fall`]).concat("move_night", "move_day");
  for (const name of names) assert.ok(size(name) > 1000, `${name}.anim is ${size(name)} bytes`);
});
