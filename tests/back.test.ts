// The back display: its help lines fit (widths from the bar's own small font), its title names night or day, and it
// dims with the Brightness setting. Run: npm test
import assert from "node:assert/strict";
import { test } from "node:test";
import { HELP_LINES, backOf, shade } from "../src/back.ts";
import { width } from "./font.ts";

test("the help lines name every control, Start first and Back last, and fit in 140 px", () => {
  const all = HELP_LINES.join("   ");
  for (const control of ["START:", "OK:", "TURN:", "BACK: LEAVE"]) assert.ok(all.includes(control), control);
  assert.ok(HELP_LINES[0].startsWith("START:"));
  assert.ok(HELP_LINES[HELP_LINES.length - 1].includes("BACK:"));
  for (const line of HELP_LINES) assert.ok(width(line) <= 140, `${line}: ${width(line)} px`);
  const ids = backOf({ scene: "Pine Cabin", night: true, status: "", counts: "", strength: 0, light: 100 }).map((e) => e.id);
  assert.deepEqual(ids.filter((id) => id.startsWith("b_h")), HELP_LINES.map((_, k) => `b_h${k}`));
});

test("the title says whether it is night or day in the globe", () => {
  const title = (night: boolean): string | undefined =>
    (backOf({ scene: "Pine Cabin", night, status: "", counts: "", strength: 0, light: 100 }) as unknown as { id: string; text?: string }[]).find((e) => e.id === "b_title")?.text;
  assert.equal(title(true), "FLURRY: GLOBE AT NIGHT");
  assert.equal(title(false), "FLURRY: GLOBE BY DAY");
  for (const night of [true, false]) assert.ok(width(title(night) ?? "") <= 140);
});

test("the back display dims with the Brightness setting", () => {
  type Shown = { id: string; color?: string; fill_colors?: string[] };
  const at = (light: number): Shown[] => backOf({ scene: "Snowman", night: true, status: "", counts: "", strength: 2, light }) as unknown as Shown[];
  const alpha = (e: Shown | undefined): number => parseInt((e?.color ?? e?.fill_colors?.[0] ?? "").slice(7), 16);
  const bright = at(100);
  const night = at(15);
  for (const id of ["b_title", "b_scene", "b_status", "b_rule", "b_h0", "b_m1", "b_m3"]) {
    const a = alpha(bright.find((e) => e.id === id));
    const b = alpha(night.find((e) => e.id === id));
    assert.ok(b < a && b >= 1, `${id}: ${a} at Bright, ${b} at Night`);
  }
  assert.equal(shade(0xff, 100), "#FFFFFFFF");
  assert.equal(shade(0x60, 50), "#FFFFFF30");
});
