// Night and day: OK fades the sky under the globe from one to the other in a second (dusk or dawn), then the sky
// rests in its loop. The globe leaves its own sky see-through, so the change never interrupts a shake. A press during
// a fade is kept: when the fade ends, the sky fades back. Tested in tests/sky.test.ts.
import { createTimer } from "./timer.ts";

export type SkySection = "night" | "day" | "dusk" | "dawn";

/** The loop is named this long after a fade's last frame, so it follows a frame that is already showing. The fade
 * holds its last frame a second longer in the file, so it never ends on nothing before the loop starts. */
const FADE_SLACK_MS = 60;

export interface Sky {
  /** Night or day as last chosen (what is kept, and what the back display names), even while it fades there. */
  readonly night: boolean;
  /** The section of the scene's sky file to show. */
  readonly section: SkySection;
  /** Counts the sections shown and names the element: a new one starts from its first frame. */
  readonly turn: number;
  /** Whether a fade plays (played once) rather than a loop. */
  readonly fading: boolean;
  /** OK: the other one. */
  toggle(): void;
  /** Shows the loop of the sky chosen at once, as a new element: after the bar cleared the display. */
  settle(): void;
  /** Stops the fade's timer, on leaving. */
  close(): void;
}

/** `changed` is called whenever the section to show changes. */
export function createSky(night: boolean, fadeMs: number, changed: () => void): Sky {
  const timer = createTimer();
  let wanted = night;
  let shown = night;
  let section: SkySection = night ? "night" : "day";
  let turn = 0;

  const show = (next: SkySection): void => {
    section = next;
    turn += 1;
    changed();
  };

  const fade = (): void => {
    show(wanted ? "dusk" : "dawn");
    const target = wanted;
    timer.start(fadeMs + FADE_SLACK_MS, () => {
      shown = target;
      if (wanted !== shown) fade();
      else show(shown ? "night" : "day");
    });
  };

  return {
    get night() {
      return wanted;
    },
    get section() {
      return section;
    },
    get turn() {
      return turn;
    },
    get fading() {
      return timer.pending;
    },
    toggle() {
      wanted = !wanted;
      if (!timer.pending) fade();
      else changed();
    },
    settle() {
      timer.cancel();
      shown = wanted;
      show(shown ? "night" : "day");
    },
    close() {
      timer.cancel();
    },
  };
}
