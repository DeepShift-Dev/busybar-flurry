// The app's settings. They are read when the app starts and again every few seconds, so a change made on the BUSY
// Bar (or its web page) shows without a restart. All are pick-lists or switches, so they can be set on the bar.
import { loadValues } from "@shared/settings";
import { createTimer } from "./timer.ts";

/** What the globe does between shakes: a flake now and then, soft snow all the time, or nothing. */
export type Between = "flake" | "snow" | "still";

export interface Config {
  /** How bright the picture is, in percent. */
  readonly light: number;
  readonly between: Between;
  /** The globe shakes itself (gently) this often, in minutes; 0 never. */
  readonly auto: number;
  readonly sound: boolean;
  /** The status lights blink once when Start shakes the globe. */
  readonly lights: boolean;
  /** "Show tips: Always": the tips show at every launch, not only the first. */
  readonly tipsAlways: boolean;
}

const LIGHT: Record<string, number> = { bright: 100, dim: 55, night: 28 };

export const DEFAULTS: Config = { light: 100, between: "flake", auto: 0, sound: true, lights: true, tipsAlways: false };

/** The settings as saved; null when the BUSY Bar did not answer. */
async function loadConfig(): Promise<Config | null> {
  const values = await loadValues();
  if (values === null) return null;
  const auto = Number(values.auto);
  const between = values.between;
  return {
    light: LIGHT[String(values.brightness)] ?? DEFAULTS.light,
    between: between === "snow" || between === "still" ? between : "flake",
    auto: auto === 15 || auto === 60 ? auto : 0,
    sound: values.sound !== false,
    lights: values.lights !== false,
    tipsAlways: values.show_tips === "always",
  };
}

function sameConfig(a: Config, b: Config): boolean {
  return a.light === b.light && a.between === b.between && a.auto === b.auto && a.sound === b.sound && a.lights === b.lights && a.tipsAlways === b.tipsAlways;
}

/** How often the settings are read again: a change on the web page shows within 5 seconds. */
const READ_EVERY_MS = 4000;

/**
 * Reads the settings now and every few seconds, and calls `use` with them the first time and whenever they change.
 * When the bar does not answer the first time, the defaults are used. Returns the function that stops watching.
 */
export function watchConfig(use: (config: Config) => void, report: (err: unknown) => void): () => void {
  const timer = createTimer();
  let current: Config | null = null;
  let stopped = false;

  const take = (config: Config): void => {
    if (current !== null && sameConfig(current, config)) return;
    current = config;
    use(config);
  };

  const read = async (): Promise<void> => {
    try {
      const loaded = await loadConfig();
      if (!stopped) take(loaded ?? current ?? DEFAULTS);
    } catch (err) {
      report(err);
      if (!stopped && current === null) take(DEFAULTS);
    } finally {
      if (!stopped) timer.start(READ_EVERY_MS, () => void read());
    }
  };

  void read();
  return () => {
    stopped = true;
    timer.cancel();
  };
}
