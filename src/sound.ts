// The shake sounds: one, two or three swishes for the three strengths. Each press plays its own; a new one cuts
// off the last.
import { device } from "@shared/device";
import { SHAKE_MS } from "./lengths.ts";
/** A sound this near its end is left to end: the BUSY Bar refuses a stop when nothing plays. */
const NEARLY_OVER_MS = 150;

export interface Player {
  shake(strength: number): void;
  stop(): void;
}

export function createPlayer(app: string, report: (err: unknown) => void): Player {
  let until = 0;
  return {
    shake(strength: number): void {
      const level = Math.max(1, Math.min(3, strength));
      until = Date.now() + SHAKE_MS[level];
      void device.AudioPlay({ application_name: app, path: `sounds/shake${level}.snd` }).catch(report);
    },
    stop(): void {
      if (Date.now() >= until - NEARLY_OVER_MS) return;
      until = 0;
      void device.AudioStop().catch(() => undefined);
    },
  };
}
