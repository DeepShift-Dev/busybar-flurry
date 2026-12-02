// The first-launch tips: one control each and what it does, laid over the globe while its first snow settles, so the
// scene shows from the first moment. They follow each other by themselves; a control moves on one card at once and
// does nothing else, so no card is skipped and no shake happens by accident. A wheel turn counts once in 0.6 s (one
// turn sends several clicks). Back puts them away and stays in the app. They are marked seen only when the last card
// has shown or Back put them away: an app closed partway shows them again next time. With "Show tips: Always" they
// show at every launch.
import type { Button } from "./buttons.ts";
import { createTimer } from "./timer.ts";

/** A tip card: the button it pictures, the control, and what it does. */
export interface Card {
  readonly button: Button;
  readonly control: string;
  readonly effect: string;
}

export const CARDS: readonly Card[] = [
  { button: "start", control: "Press Start", effect: "to shake it" },
  { button: "start", control: "Start again", effect: "to shake harder" },
  { button: "turn", control: "Turn the wheel", effect: "for a new scene" },
  { button: "ok", control: "Press OK", effect: "for day or night" },
  { button: "back", control: "Press Back", effect: "to leave" },
];

/** The globe shows alone this long before the first card: the scene is the first thing seen. */
export const FIRST_CARD_AFTER_MS = 1200;
/** How long each card stays when no control moves it on. */
export const CARD_MS = 2200;
/** A wheel turn this soon after a card came up does not move it on. */
export const TURN_GUARD_MS = 600;

export interface Hints {
  /** Starts the cards, unless they were seen before and `always` is false. */
  start(always: boolean): void;
  /** Whether the tips are running (a card shows, or the first is about to). */
  readonly active: boolean;
  /** A control used during the tips: the next card, or the end after the last. A turn too soon counts for nothing. */
  step(turn: boolean): void;
  /** Back: puts them away and marks them seen. */
  end(): void;
  /** Stops without marking them seen: leaving the app before they ended shows them again next time. */
  close(): void;
  /** The card showing, or null. */
  readonly card: Card | null;
}

export interface HintStore {
  seen(): boolean;
  markSeen(): void;
}

/** `changed` is called whenever the card showing changes. */
export function createHints(changed: () => void, store: HintStore, report: (err: unknown) => void, now: () => number = Date.now): Hints {
  const timer = createTimer();
  let index = -1;
  let running = false;
  let shownAt = 0;

  const finish = (): void => {
    if (!running) return;
    running = false;
    index = -1;
    timer.cancel();
    try {
      store.markSeen();
    } catch (err) {
      report(err);
    }
  };

  const advance = (): void => {
    if (index + 1 < CARDS.length) {
      index += 1;
      shownAt = now();
      timer.start(CARD_MS, advance);
    } else {
      finish();
    }
    changed();
  };

  return {
    start(always) {
      if (running) return;
      let seen = false;
      try {
        seen = store.seen();
      } catch (err) {
        report(err);
      }
      if (seen && !always) return;
      running = true;
      index = -1;
      timer.start(FIRST_CARD_AFTER_MS, advance);
    },
    get active() {
      return running;
    },
    step(turn) {
      if (!running) return;
      if (turn && index >= 0 && now() - shownAt < TURN_GUARD_MS) return;
      advance();
    },
    end() {
      if (!running) return;
      finish();
      changed();
    },
    close() {
      running = false;
      timer.cancel();
    },
    get card() {
      return running && index >= 0 ? CARDS[index] : null;
    },
  };
}
