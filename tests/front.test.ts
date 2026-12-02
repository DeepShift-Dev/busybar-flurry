// The tip cards on the front display: each pictures its button, names its control in button blue, and fits beside
// the picture (widths from the bar's own small font). Run: npm test
import assert from "node:assert/strict";
import { test } from "node:test";
import { BUTTON_BLUE, advance } from "../src/buttons.ts";
import { CARD_SOFT, CARD_TEXT_X, hintOf } from "../src/front.ts";
import { CARDS } from "../src/hints.ts";
import { SMALL, width } from "./font.ts";

test("every tip card fits beside its button picture: 56 px from x 15 to the 1 px right margin", () => {
  for (const { control, effect } of CARDS) {
    assert.ok(width(control) <= 56, `${control}: ${width(control)}`);
    assert.ok(width(effect) <= 56, `${effect}: ${width(effect)}`);
  }
});

test("every tip card pictures its button, above the shade like the words", () => {
  const want: Record<string, string> = { Start: "start", Turn: "turn", OK: "ok", Back: "back" };
  for (const card of CARDS) {
    const named = Object.keys(want).find((word) => card.control.includes(word));
    assert.ok(named !== undefined, `${card.control} names a button`);
    assert.equal(card.button, want[named]);
    const elements = hintOf(card) as unknown as { id: string; type: string; z_index?: number; x?: number }[];
    const picture = elements.find((e) => e.id === "h_btn");
    const plate = elements.find((e) => e.id === "h_plate");
    const words = elements.find((e) => e.id === "h0" || e.id.startsWith("h0_"));
    assert.equal(picture?.type, "xpmbitmap");
    assert.ok((picture?.z_index ?? 0) > (plate?.z_index ?? 0));
    assert.equal(picture?.z_index, words?.z_index);
    assert.equal(elements.filter((e) => e.id.startsWith("h0")).sort((a, b) => (a.x ?? 0) - (b.x ?? 0))[0]?.x, CARD_TEXT_X);
  }
});

test("the in-app width table matches the bar's small font", () => {
  for (let code = 32; code < 127; code += 1) {
    const letter = String.fromCharCode(code);
    if (SMALL.has(letter)) assert.equal(advance(letter), SMALL.get(letter), `"${letter}"`);
  }
});

test("each card names its control in button blue, the rest in the line's colour, the parts side by side", () => {
  type Text = { id: string; type: string; text?: string; color?: string; x?: number; y?: number; z_index?: number };
  for (const card of CARDS) {
    const elements = hintOf(card) as unknown as Text[];
    for (const [prefix, line, own] of [["h0", card.control, "#FFFFFFFF"], ["h1", card.effect, CARD_SOFT]] as const) {
      const parts = elements.filter((e) => e.id === prefix || e.id.startsWith(`${prefix}_`)).sort((a, b) => (a.x ?? 0) - (b.x ?? 0));
      assert.equal(parts.map((e) => e.text).join(" "), line, "the words read as before");
      for (const part of parts) {
        const control = /^(Hold Start|Hold OK|Start|OK|Back|Turn)$/.test(part.text ?? "");
        assert.equal(part.color, control ? BUTTON_BLUE : own, `"${part.text}" in ${card.control}`);
        assert.equal(part.z_index, elements.find((e) => e.id === "h_btn")?.z_index, "above the shade");
      }
      for (let i = 1; i < parts.length; i += 1) {
        assert.equal(parts[i].x, (parts[i - 1].x ?? 0) + advance(`${parts[i - 1].text} `), "no gap, no overlap");
      }
    }
    assert.ok(elements.some((e) => e.color === BUTTON_BLUE), `${card.control} has a blue control name`);
  }
});
