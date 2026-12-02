// The screen helper (src/screen.ts) against a stand-in for the BUSY Bar. Firmware 1.5.1 answers 409 to an app's draws
// and clears while a BUSY or custom timer runs or is paused: the app must keep its newest frame, say nothing, and
// draw it whole once the bar lets it. Run: npm test
import assert from "node:assert/strict";
import { test } from "node:test";
import { OFF_X, createScreen, refused, type Displays, type Element } from "../src/screen.ts";

const RETRY = 10;
const wait = (ms: number): Promise<void> => new Promise((done) => setTimeout(done, ms));
const text = (id: string, words: string): Element => ({ id, type: "text", text: words, x: 1, y: 1, font: "small", color: "#FFFFFFFF" });
const words = (element: Element | undefined): string | undefined => (element?.type === "text" ? element.text : undefined);
const http = (status: number): Error => Object.assign(new Error(`HTTP ${status}`), { status });

/** A bar that keeps its elements by id. While `timer` is set it refuses every draw and clear with 409; `broken`
 * fails draws with 500. */
function fakeBar() {
  const elements = new Map<string, Element>();
  const calls: string[] = [];
  const bar = {
    timer: false,
    broken: false,
    elements,
    calls,
    client: {
      async DisplayDraw(params) {
        calls.push(`draw ${(params.elements ?? []).map((e) => e.id).join(",")}`);
        if (bar.timer) throw http(409);
        if (bar.broken) throw http(500);
        for (const e of params.elements ?? []) elements.set(e.id, e);
      },
      async DisplayClear(params) {
        calls.push(`clear ${params.element_ids?.join(",") ?? "all"}`);
        if (bar.timer) throw http(409);
        if (params.element_ids === undefined) elements.clear();
        else for (const id of params.element_ids) elements.delete(id);
      },
    } satisfies Displays,
  };
  return bar;
}

test("a 409 is a refusal; other failures are not", () => {
  assert.ok(refused(http(409)));
  assert.ok(refused(new Error("HTTP 409 Conflict")));
  assert.ok(!refused(http(500)));
  assert.ok(!refused("409"));
});

test("while a timer holds the displays, nothing is said, and the newest frame is drawn whole after", async () => {
  const bar = fakeBar();
  const errors: unknown[] = [];
  const screen = createScreen("app", bar.client, (err) => errors.push(err), RETRY);
  screen.show([text("g1", "globe one"), text("back", "Pine Cabin")]);
  await wait(5);
  assert.deepEqual([...bar.elements.keys()].sort(), ["back", "g1"]);

  // A BUSY session starts: draws and clears are refused.
  bar.timer = true;
  screen.show([text("g2", "globe two"), text("back", "Pine Cabin")]);
  await wait(5);
  screen.show([text("g3", "globe three"), text("back", "Snowman")]);
  await wait(4 * RETRY);
  assert.equal(errors.length, 0, "a refusal is expected, not an error");
  assert.ok(bar.calls.filter((c) => c === "clear all").length >= 2, "it keeps trying");

  // The session ends: the display is cleared and the newest frame sent whole, the stale globe gone.
  bar.timer = false;
  await wait(3 * RETRY);
  assert.deepEqual([...bar.elements.keys()].sort(), ["back", "g3"]);
  assert.equal(words(bar.elements.get("back")), "Snowman");
  screen.close();
});

test("another failure is said once per run, and the frame still goes through after", async () => {
  const bar = fakeBar();
  const errors: unknown[] = [];
  const screen = createScreen("app", bar.client, (err) => errors.push(err), RETRY);
  bar.broken = true;
  screen.show([text("a", "1")]);
  await wait(5 * RETRY);
  assert.equal(errors.length, 1);
  bar.broken = false;
  await wait(3 * RETRY);
  assert.equal(words(bar.elements.get("a")), "1");
  screen.close();
});

test("only changed elements are sent, the gone one moved off in the same request, and nothing after close", async () => {
  const bar = fakeBar();
  const screen = createScreen("app", bar.client, () => undefined, RETRY);
  screen.show([text("a", "1"), text("b", "2")]);
  await wait(5);
  screen.show([text("a", "1"), text("c", "3")]);
  await wait(5);
  assert.deepEqual(bar.calls, ["draw a,b", "draw c,b", "clear b"]);
  screen.close();
  screen.show([text("d", "4")]);
  await wait(5);
  assert.equal(bar.calls.length, 3);
});

test("after a reset the next frame goes out whole, and a request the reset overtook fails without a word", async () => {
  const bar = fakeBar();
  const errors: unknown[] = [];
  const screen = createScreen("t", bar.client, (e) => errors.push(e), RETRY);
  screen.show([text("a", "one"), text("b", "two")]);
  await wait(5);
  bar.elements.clear(); // the bar cleared the app's elements on a short Back
  screen.reset();
  screen.show([text("a", "one"), text("b", "two")]);
  await wait(5);
  assert.equal(words(bar.elements.get("a")), "one");
  assert.equal(words(bar.elements.get("b")), "two");

  // A draw on its way when the bar clears and the app resets: refused, ignored, and the newer frame still drawn.
  let refuse = true;
  const draw = bar.client.DisplayDraw;
  bar.client.DisplayDraw = async (params) => {
    if (refuse) {
      refuse = false;
      screen.reset();
      screen.show([text("a", "three")]);
      throw new Error("element_ids is non-existent");
    }
    return draw(params);
  };
  screen.show([text("a", "changed")]);
  await wait(5);
  assert.equal(words(bar.elements.get("a")), "three");
  assert.equal(errors.length, 0);
  screen.close();
});

test("one request swaps the screen: every gone element moved off in the new frame's draw, no clear before, the clear after", async () => {
  const bar = fakeBar();
  const frames: Element[][] = [];
  const draw = bar.client.DisplayDraw;
  bar.client.DisplayDraw = async (params) => {
    frames.push(params.elements ?? []);
    return draw(params);
  };
  const screen = createScreen("app", bar.client, () => undefined, RETRY);
  const picture: Element = { id: "h_btn", type: "xpmbitmap", data: "! XPM2", x: 1, y: 2 };
  screen.show([text("g1", "globe"), text("h0", "Press OK"), picture]);
  await wait(5);
  screen.show([text("g2", "globe two")]);
  await wait(5);
  assert.deepEqual(bar.calls, ["draw g1,h0,h_btn", "draw g2,g1,h0,h_btn", "clear g1,h0,h_btn"]);
  const swap = frames[1];
  for (const id of ["g1", "h0", "h_btn"]) {
    const moved = swap.find((e) => e.id === id);
    assert.equal(moved?.x, OFF_X, `${id} is moved off`);
  }
  assert.equal(swap.find((e) => e.id === "h_btn")?.type, "xpmbitmap", "its type is kept");
  assert.equal(swap.find((e) => e.id === "g2")?.x, 1, "the new element at its own place");
  assert.deepEqual([...bar.elements.keys()], ["g2"]);
  screen.close();
});

test("after a reset nothing the bar kept is left behind: the display is cleared before the frame goes out whole", async () => {
  const bar = fakeBar();
  const screen = createScreen("app", bar.client, () => undefined, RETRY);
  screen.show([text("g1", "cabin"), text("s1", "night sky")]);
  await wait(5);
  // A short Back on firmware 1.4.1 or 1.5.1: the bar keeps the app's elements; the app resets and draws new ones.
  screen.reset();
  screen.show([text("g2", "cabin again"), text("s2", "night sky")]);
  await wait(5);
  assert.deepEqual([...bar.elements.keys()].sort(), ["g2", "s2"], "the old globe and sky are gone");
  assert.equal(bar.calls[1], "clear all");
  screen.close();
});
