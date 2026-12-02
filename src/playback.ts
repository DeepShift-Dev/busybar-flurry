// The globe's playback: which scene shows, which section of its file plays, and the move from one scene to the next.
//
// The snow can rest in five patterns (even, drifted left, drifted right, heaped in the middle, banked against the
// walls), each with its own loop. A scene's file holds those loops and every shake and arrival, each settling into a
// pattern other than the one it started from: a section is named, and when it has played, the loop of its pattern
// is named as a new element, so the picture goes on without a step and the snow lies differently after every shake.
//
// A turn plays the move: the view zooms out to the globes in a row on a table, slides to the next and zooms in. It
// ends on a frame exactly like the next scene's arrival over its sky, which then start together.
import { MOVE_FRAMES, SCENES, SECTIONS, type SceneArt, type SectionKind } from "./art.ts";
import { random } from "./chance.ts";
import { airborne, busy, chooseSection, FRAME_MS, lengthOf, strengthAfter, type Kind, type Playing } from "./globe.ts";
import { createTimer } from "./timer.ts";

/** A loop is named this long after a section's last frame, so it follows a frame that is already showing. */
const SECTION_SLACK_MS = 60;

/** The move from one scene to the next, as it was started. */
export interface Move {
  readonly from: number;
  readonly by: 1 | -1;
  readonly night: boolean;
}

export interface Playback {
  /** The scene showing (during a move, the one it moves to). */
  readonly scene: SceneArt;
  /** The section playing; null before the first. */
  readonly playing: Playing | null;
  /** Sections ever started: names the globe's element, so each section starts afresh. */
  readonly turn: number;
  /** The move playing, or null. */
  readonly moving: Move | null;
  /** Moves ever started: names the move's element. */
  readonly moves: number;
  /** Whether the globe rests in a loop (no section, no move). */
  resting(): boolean;
  /** The section the back display should name while it plays, or null. */
  shaking(now: number): Playing | null;
  /** The scene's arrival, its snow still in the air: at the start. */
  arrive(): void;
  /** How hard a shake starts now: a press soon after the last one shakes harder; one by itself is gentle. */
  strengthNow(pressed: boolean, now: number): number;
  /** A shake of this strength, from the air when snow is still falling; `led` blinks as it is drawn. */
  shake(strength: number, pressed: boolean, led?: string): void;
  /** The move to the next or the previous scene, under this sky. */
  turnTo(by: 1 | -1, night: boolean): void;
  /** After the bar cleared the display: the section playing starts again as a new element. */
  restart(): void;
  close(): void;
}

/** `start` is the scene to show first; `draw` draws the frame, with a blink of the status lights when given one. */
export function createPlayback(start: number, draw: (led?: string) => void): Playback {
  const sectionTimer = createTimer();
  const moveTimer = createTimer();
  let here = start;
  let playing: Playing | null = null;
  let turn = 0;
  let moving: Move | null = null;
  let moves = 0;
  /** The pattern of snow the globe rests in (0 even, 1 drifted left, 2 drifted right, 3 heaped, 4 banked). */
  let pattern = 0;
  let lastPress = 0;
  /** The section each kind played last, so the next one differs. */
  const lastOf: Partial<Record<Kind, string>> = {};

  const scene = (): SceneArt => SCENES[here];

  /** The loop of the pattern the last section settled into, as a new element: it starts on the frame the section
   * ended on. */
  const rest = (): void => {
    turn += 1;
    pattern = playing?.pattern ?? pattern;
    playing = { section: `idle${pattern}`, kind: "idle", strength: 0, pattern, started: Date.now(), ms: 0 };
    draw();
  };

  /** A section of this kind played once, chosen to start from the snow showing and settle differently, then rest. */
  const play = (kind: SectionKind, strength: number, led?: string): void => {
    const section = chooseSection(SECTIONS, kind, strength, pattern, lastOf[kind], random);
    if (section === null) return;
    turn += 1;
    lastOf[kind] = section.name;
    const ms = lengthOf(scene(), section.name);
    playing = { section: section.name, kind, strength, pattern: section.to, started: Date.now(), ms };
    sectionTimer.start(ms + SECTION_SLACK_MS, rest);
    draw(led);
  };

  return {
    get scene() {
      return scene();
    },
    get playing() {
      return playing;
    },
    get turn() {
      return turn;
    },
    get moving() {
      return moving;
    },
    get moves() {
      return moves;
    },
    resting: () => moving === null && playing?.kind === "idle",
    shaking: (now) => (moving === null && playing !== null && busy(playing, now) ? playing : null),
    arrive: () => play("arrive", 0),
    strengthNow: (pressed, now) => (pressed ? strengthAfter(playing?.strength ?? 0, lastPress, now) : 1),
    shake(strength, pressed, led) {
      const now = Date.now();
      if (pressed) lastPress = now;
      play(airborne(playing, now) ? "boost" : "shake", strength, led);
    },
    turnTo(by, night) {
      sectionTimer.cancel();
      moving = { from: here, by, night };
      moves += 1;
      here = (here + by + SCENES.length) % SCENES.length;
      lastPress = 0;
      draw();
      moveTimer.start(MOVE_FRAMES * FRAME_MS + SECTION_SLACK_MS, () => {
        moving = null;
        play("arrive", 0);
      });
    },
    restart() {
      if (playing === null) return;
      turn += 1;
      if (playing.kind !== "idle" && busy(playing, Date.now())) {
        playing = { ...playing, started: Date.now() };
        sectionTimer.start(playing.ms + SECTION_SLACK_MS, rest);
      }
    },
    close() {
      sectionTimer.cancel();
      moveTimer.cancel();
    },
  };
}
