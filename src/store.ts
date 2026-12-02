// What the app remembers between launches: the scene, night or day, whether the tips were shown, and the shake counts. Written at
// the first change, then at most every 2 s while changes go on, and when the app is left (src/throttle.ts): each
// write rewrites flash. A value that has not changed is not written again.
const SCENE = "scene";
const HINT = "hint";
const SKY = "sky";
const STATS = "stats";

export interface Stats {
  /** Shakes ever made with Start. */
  readonly total: number;
  /** The day `today` counts, as "YYYY-MM-DD" on the bar's clock. */
  readonly day: string;
  readonly today: number;
  /** When Start last shook the globe, in ms since 1970; 0 never. */
  readonly last: number;
}

const NO_STATS: Stats = { total: 0, day: "", today: 0, last: 0 };

function read(key: string): string | null {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}

function write(key: string, value: string): void {
  if (read(key) !== value) localStorage.setItem(key, value);
}

export const savedScene = (): string | null => read(SCENE);
export const saveScene = (id: string): void => write(SCENE, id);
/** Night unless day was chosen: the scenes were drawn for the night first. */
export const savedNight = (): boolean => read(SKY) !== "day";
export const saveNight = (night: boolean): void => write(SKY, night ? "night" : "day");
export const hintSeen = (): boolean => read(HINT) === "1";
export const markHintSeen = (): void => write(HINT, "1");

export function savedStats(): Stats {
  const text = read(STATS);
  if (text === null) return NO_STATS;
  try {
    const v = JSON.parse(text) as Partial<Stats>;
    const num = (n: unknown): number => (typeof n === "number" && Number.isFinite(n) && n >= 0 ? n : 0);
    return { total: num(v.total), day: typeof v.day === "string" ? v.day : "", today: num(v.today), last: num(v.last) };
  } catch {
    return NO_STATS;
  }
}

export const saveStats = (stats: Stats): void => write(STATS, JSON.stringify(stats));
