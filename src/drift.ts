// The quiet between shakes: now and then one flake drifts down over the globe at rest. This module only keeps time;
// main.ts decides when the globe rests and draws the flake.
import { random } from "./chance.ts";
import { FRAME_MS, pick, randomIn } from "./globe.ts";
import { createTimer } from "./timer.ts";

/** A flake drifts down this often. */
const EVERY_MS: readonly [number, number] = [20000, 60000];
/** A flake's element is taken away this long after its last frame. */
const SLACK_MS = 200;

export interface Drift {
  /** The section showing (d0, d1, ...), or null. */
  readonly section: string | null;
  /** Counts the flakes started: names each one's element. */
  readonly turn: number;
  /** Takes away the flake showing, if there is one. */
  stop(): void;
  /** Stops for good. */
  close(): void;
}

/**
 * `lengths()` gives the frames of each drift section of the scene showing; `wanted()` says whether a flake may
 * fall now (the globe rests and the setting asks for one); `changed()` redraws.
 */
export function createDrift(lengths: () => readonly number[], wanted: () => boolean, changed: () => void): Drift {
  const next = createTimer();
  const gone = createTimer();
  let index = -1;
  let last = -1;
  let turn = 0;

  const stop = (): void => {
    gone.cancel();
    index = -1;
  };

  const plan = (): void => {
    next.start(randomIn(EVERY_MS, random), () => {
      const frames = lengths();
      if (wanted() && index < 0 && frames.length > 0) {
        index = pick(frames.map((_, k) => k), last, random);
        last = index;
        turn += 1;
        gone.start(frames[index] * FRAME_MS + SLACK_MS, () => {
          index = -1;
          changed();
        });
        changed();
      }
      plan();
    });
  };

  plan();
  return {
    get section() {
      return index >= 0 ? `d${index}` : null;
    },
    get turn() {
      return turn;
    },
    stop,
    close() {
      stop();
      next.cancel();
    },
  };
}
