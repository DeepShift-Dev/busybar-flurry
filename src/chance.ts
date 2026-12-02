// Chance that differs from one launch to the next. The BUSY Bar's Math.random starts from the same seed at every
// launch, so the snow would settle in the same order every time; this generator is seeded from the clock instead.

/** A number from 0 up to 1, like Math.random. */
export type Random = () => number;

/** Mulberry32: small, fast and even enough for snow. */
export function seeded(seed: number): Random {
  let state = seed >>> 0;
  return () => {
    state = (state + 0x6d2b79f5) >>> 0;
    let t = state;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** The app's one source of chance. */
export const random: Random = seeded(Date.now());
