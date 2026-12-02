// The app's one way to the displays. At most one draw request is in flight; a frame asked for meanwhile waits, and
// only the newest waiting frame is sent. Only elements that changed are sent. One request swaps the screen: the
// elements a frame no longer has go in the same request as the new ones, moved off the display (x OFF_X) under their
// own ids, so the bar never shows old and new together, nor a moment with neither. A clear of those ids follows; they
// are off the display by then, so it shows nothing.
//
// A request can be refused. Firmware 1.5.1 answers 409 to an app's draws and clears while a BUSY or custom timer is
// running or paused: its timer screen holds the displays. Nothing breaks: the newest frame is kept and sent again,
// after a clear and whole, every retry interval until the bar takes it. A refusal is expected, so it is not
// reported; any other failure is reported once per run of failures.
//
// After a short Back the bar may clear the app's elements by itself (firmware 1.3.1 does; 1.4.1 and 1.5.1 keep them).
// `reset()` clears the display and sends the next frame whole, so it is right either way: nothing the bar kept is left
// behind unseen. A request already on its way when that happened can fail ("element_ids is non-existent"), and such
// a failure is ignored.
import type { DisplayClearParams, DisplayDrawParams } from "@busy-app/busy-lib";
import { createTimer } from "./timer.ts";

export type Element = NonNullable<DisplayDrawParams["elements"]>[number];

/** The two calls the screen makes: the app's device client (shared/device.ts), or a stand-in in the tests. */
export interface Displays {
  DisplayDraw(params: DisplayDrawParams): Promise<unknown>;
  DisplayClear(params: DisplayClearParams): Promise<unknown>;
}

/** Where an element the new frame no longer has is moved, in the same request, before it is cleared. */
export const OFF_X = -1000;

/** The app's draw priority: under the bar's own timer screens, which refuse it with 409 while they hold the displays. */
const PRIORITY = 50;

/** How long a frame the bar did not take waits before it is sent again. */
export const RETRY_MS = 4000;

/** Whether the bar refused a request because something of higher priority (a BUSY timer) holds the displays. */
export function refused(err: unknown): boolean {
  if (err === null || typeof err !== "object") return false;
  const { status, message } = err as { status?: unknown; message?: unknown };
  return status === 409 || (typeof message === "string" && /\b409\b|low priority/i.test(message));
}

export interface Screen {
  /** Shows a frame; with `led` (#RRGGBBAA) the status lights blink once as it goes out. */
  show(frame: Element[], led?: string): void;
  /** The displays may have been cleared by the bar, or not: the next frame clears them and goes out whole. */
  reset(): void;
  close(): void;
}

export function createScreen(app: string, displays: Displays, report: (err: unknown) => void, retryMs = RETRY_MS): Screen {
  /** What the displays show: each element as last sent, and its JSON to compare with. */
  let sent = new Map<string, { json: string; element: Element }>();
  let waiting: Element[] | null = null;
  let blink: string | undefined;
  let sending = false;
  let closed = false;
  /** The displays are in an unknown state: the next frame clears them first and is sent whole. */
  let dirty = false;
  /** From a failed request until one goes through: a run of the same failure is reported once. */
  let failing = false;
  const retry = createTimer();
  let retrying = false;
  /** Counts resets: a request started before the latest one may fail without a word. */
  let generation = 0;

  async function send(frame: Element[], led: string | undefined, gen: number): Promise<void> {
    if (dirty) {
      sent = new Map();
      await displays.DisplayClear({ application_name: app });
      dirty = false;
    }
    const now = new Map<string, { json: string; element: Element }>();
    const changed: Element[] = [];
    for (const element of frame) {
      const json = JSON.stringify(element);
      now.set(element.id, { json, element });
      if (sent.get(element.id)?.json !== json) changed.push(element);
    }
    const gone: string[] = [];
    const away: Element[] = [];
    sent.forEach(({ element }, id) => {
      if (now.has(id)) return;
      gone.push(id);
      // The element as last drawn, its type kept (the bar refuses a change of type under an id), moved off.
      away.push({ ...element, x: OFF_X } as Element);
    });
    if (changed.length > 0 || away.length > 0 || (led !== undefined && frame.length > 0)) {
      const elements = changed.length > 0 || away.length > 0 ? [...changed, ...away] : [frame[0]];
      await displays.DisplayDraw(
        led !== undefined
          ? { application_name: app, priority: PRIORITY, led_notification_color: led, elements }
          : { application_name: app, priority: PRIORITY, elements },
      );
    }
    if (gone.length > 0) await displays.DisplayClear({ application_name: app, element_ids: gone });
    if (gen === generation) sent = now;
  }

  async function pump(): Promise<void> {
    if (sending || retrying) return;
    sending = true;
    while (waiting !== null && !closed) {
      const frame = waiting;
      const led = blink;
      waiting = null;
      blink = undefined;
      const gen = generation;
      try {
        await send(frame, led, gen);
        failing = false;
      } catch (err) {
        // A reset overtook it: the displays were cleared meanwhile, and the next frame goes out whole anyway.
        if (gen !== generation) continue;
        // Kept, unless a newer frame came meanwhile; the blink is a moment and is not repeated.
        dirty = true;
        if (waiting === null) waiting = frame;
        if (closed) break;
        if (!failing && !refused(err)) report(err);
        failing = true;
        retrying = true;
        retry.start(retryMs, () => {
          retrying = false;
          void pump();
        });
        break;
      }
    }
    sending = false;
  }

  return {
    show(frame: Element[], led?: string): void {
      if (led !== undefined) blink = led;
      waiting = frame;
      void pump();
    },
    reset(): void {
      generation += 1;
      sent = new Map();
      dirty = true;
    },
    close(): void {
      closed = true;
      retry.cancel();
    },
  };
}
