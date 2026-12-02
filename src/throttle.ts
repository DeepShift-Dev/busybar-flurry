// Saving without losing a change and without wearing the flash: the first change is written at once, then at most
// once every interval while changes go on, and whatever is left when the app is left. An app closed from outside (a
// BUSY session, another app) gets no callback, so a single change must never wait to be written.
import { createTimer } from "./timer.ts";

export interface Throttle {
  /** Something changed: written now, or at the end of the interval running. */
  touch(): void;
  /** Writes what is left now (on leaving) and stops. */
  flush(): void;
}

export const SAVE_EVERY_MS = 2000;

export function createThrottle(write: () => void, ms = SAVE_EVERY_MS): Throttle {
  const timer = createTimer();
  let dirty = false;
  const fire = (): void => {
    if (!dirty) return;
    dirty = false;
    write();
    timer.start(ms, fire);
  };
  return {
    touch() {
      dirty = true;
      if (!timer.pending) fire();
    },
    flush() {
      timer.cancel();
      fire();
      timer.cancel();
    },
  };
}
