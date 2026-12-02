// What a control means. Pure, so the rules can be tested away from the bar.

/** A control used: the wheel turned one click, Start (shake), OK (night or day), or Back (leave). */
export type Intent =
  | { readonly kind: "turn"; readonly by: 1 | -1 }
  | { readonly kind: "shake" }
  | { readonly kind: "sky" }
  | { readonly kind: "leave" };

/** The part of a BUSY Bar input event the app reads. */
export interface InputEvent {
  readonly key: "encoder" | "ok" | "start" | "back";
  readonly action: string;
  readonly delta?: number;
}

/**
 * Start and OK count the moment the button goes down ("press"), so quick presses climb to a wild shake without
 * waiting for each release. Back counts on a short press, and on a held one too, so a slow press is never lost.
 */
export function decode(event: InputEvent): Intent | null {
  if (event.key === "encoder") return event.delta === undefined || event.delta === 0 ? null : { kind: "turn", by: event.delta > 0 ? 1 : -1 };
  if (event.key === "back") return event.action === "short" || event.action === "long" ? { kind: "leave" } : null;
  if (event.action !== "press") return null;
  return event.key === "start" ? { kind: "shake" } : { kind: "sky" };
}
