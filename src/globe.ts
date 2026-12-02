// The rules of the globe, apart from the screen and the clock: which section of a scene's file plays next, how hard
// a press shakes, and the words the back display uses. Pure functions, tested in tests/globe.test.ts.
import type { SceneArt, SectionArt, SectionKind } from "./art.ts";
import type { Stats } from "./store.ts";

/** The BUSY Bar plays animations at 25 frames a second. */
export const FRAME_MS = 40;
/** Start pressed again within this long after the last press shakes harder. */
const AGAIN_MS = 2500;
/** The strongest shake: 1 gentle, 2 hard, 3 wild. */
const WILDEST = 3;
/**
 * Until this share of a section has played, enough snow is in the air that the next shake starts from the air. After it, most snow lies on the scene again, and a section that starts from rest looks right.
 */
const AIRBORNE = 0.7;

export type Kind = SectionKind | "idle";

/** A section of the scene's file the globe plays, and since when (ms since 1970). */
export interface Playing {
  readonly section: string;
  readonly kind: Kind;
  readonly strength: number;
  /** The pattern of snow the globe rests in when this has played (the one it rests in, for idle). */
  readonly pattern: number;
  readonly started: number;
  /** How long it lasts in ms; 0 for idle, which loops. */
  readonly ms: number;
}

export const lengthOf = (art: SceneArt, section: string): number => (art.frames[section] ?? 0) * FRAME_MS;

/** How hard a press of Start shakes: one step harder when it follows the last press closely, up to wild. */
export function strengthAfter(strength: number, lastPress: number, now: number): number {
  return lastPress > 0 && now - lastPress < AGAIN_MS ? Math.min(WILDEST, strength + 1) : 1;
}

/** Whether much of the snow is still in the air. */
export function airborne(playing: Playing | null, now: number): boolean {
  return playing !== null && playing.ms > 0 && now - playing.started < playing.ms * AIRBORNE;
}

/** Whether the globe is still visibly busy with a section (the back display names it until it ends). */
export const busy = (playing: Playing | null, now: number): boolean =>
  playing !== null && playing.ms > 0 && now - playing.started < playing.ms;

/** One of the options, never the one used last time when there is a choice. */
export function pick<T>(options: readonly T[], last: T | undefined, random: () => number): T {
  const pool = options.length > 1 ? options.filter((o) => o !== last) : options;
  return pool[Math.min(pool.length - 1, Math.floor(random() * pool.length))];
}

/**
 * The section to play: one of this kind (and strength, for a shake) that can start from the pattern of snow showing,
 * preferring one that settles into another pattern, so the snow lies differently after each, and never the one
 * played last time when there is a choice. Null when the art has none.
 */
export function chooseSection(
  sections: readonly SectionArt[],
  kind: SectionKind,
  strength: number,
  pattern: number,
  last: string | undefined,
  random: () => number,
): SectionArt | null {
  const strong = kind === "shake" || kind === "boost";
  const fits = sections.filter((s) => s.kind === kind && (!strong || s.strength === strength) && (s.from < 0 || s.from === pattern));
  if (fits.length === 0) return null;
  const moving = fits.filter((s) => s.to !== pattern);
  const pool = moving.length > 0 ? moving : fits;
  return pick(pool, pool.find((s) => s.name === last), random);
}

/** A random time between the two ends of a range, in ms. */
export const randomIn = (range: readonly [number, number], random: () => number): number =>
  range[0] + random() * (range[1] - range[0]);

const two = (n: number): string => (n < 10 ? `0${n}` : String(n));

/** The day on the bar's own clock, as "YYYY-MM-DD". */
export const dayOf = (now: Date): string => `${now.getFullYear()}-${two(now.getMonth() + 1)}-${two(now.getDate())}`;

/** The counts after one more shake. */
export function counted(stats: Stats, now: Date): Stats {
  const day = dayOf(now);
  return { total: stats.total + 1, day, today: stats.day === day ? stats.today + 1 : 1, last: now.getTime() };
}

const MINUTE_MS = 60000;

/** "Shaken 4 min ago" and the like. A last shake in the future (the clock was set back) reads "just now". */
export function sinceText(last: number, now: number): string {
  if (last <= 0) return "Not shaken yet";
  const minutes = Math.floor(Math.max(0, now - last) / MINUTE_MS);
  if (minutes < 1) return "Shaken just now";
  if (minutes < 60) return `Shaken ${minutes} min ago`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `Shaken ${hours} h ago`;
  const days = Math.floor(hours / 24);
  return days === 1 ? "Shaken yesterday" : `Shaken ${days} days ago`;
}

export function countText(stats: Stats, now: Date): string {
  const today = stats.day === dayOf(now) ? stats.today : 0;
  return `${today} today, ${stats.total} in all`;
}

const STRENGTH_WORDS = ["", "Gentle shake", "Hard shake", "Wild shake!"] as const;

/** What the back display says the globe is doing, while a section plays. */
export function doingText(playing: Playing): string {
  switch (playing.kind) {
    case "shake":
    case "boost":
      return STRENGTH_WORDS[Math.max(1, Math.min(WILDEST, playing.strength))];
    case "arrive":
      return "Snow settling";
    default:
      return "";
  }
}
