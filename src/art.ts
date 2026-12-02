// Written by tools/make_art.py: do not edit. The scenes, and the sections of each scene's file.

/** The snow at rest: 0 even, 1 drifted left, 2 drifted right, 3 heaped in the middle, 4 banked against the walls.
 * Each has its rest loop, idle0..idle4. */
export const PATTERNS = 5;
/** Frames of each rest loop. */
export const IDLE_FRAMES = 50;

export type SectionKind = "arrive" | "shake" | "boost";

/** Frames of dusk and of dawn in each scene's sky file. */
export const SKY_FADE_FRAMES = 25;
/** Frames of each move between scenes (sections n<i> and p<i> of move_night and move_day). */
export const MOVE_FRAMES = 62;

/** A section played once: what it is, the pattern it starts from (-1: any) and the one it settles into. Its
 * length is in the scene's frames. */
export interface SectionArt {
  readonly name: string;
  readonly kind: SectionKind;
  readonly strength: number;
  readonly from: number;
  readonly to: number;
}

export const SECTIONS: readonly SectionArt[] = [
  { name: "arrive", kind: "arrive", strength: 1, from: -1, to: 0 },
  { name: "s1a0", kind: "shake", strength: 1, from: 0, to: 1 },
  { name: "s1b0", kind: "shake", strength: 1, from: 0, to: 2 },
  { name: "s1a1", kind: "shake", strength: 1, from: 1, to: 2 },
  { name: "s1b1", kind: "shake", strength: 1, from: 1, to: 3 },
  { name: "s1a2", kind: "shake", strength: 1, from: 2, to: 3 },
  { name: "s1b2", kind: "shake", strength: 1, from: 2, to: 4 },
  { name: "s1a3", kind: "shake", strength: 1, from: 3, to: 4 },
  { name: "s1b3", kind: "shake", strength: 1, from: 3, to: 0 },
  { name: "s1a4", kind: "shake", strength: 1, from: 4, to: 0 },
  { name: "s1b4", kind: "shake", strength: 1, from: 4, to: 1 },
  { name: "s2a", kind: "shake", strength: 2, from: -1, to: 1 },
  { name: "s2b", kind: "shake", strength: 2, from: -1, to: 3 },
  { name: "s2c", kind: "shake", strength: 2, from: -1, to: 4 },
  { name: "s3a", kind: "shake", strength: 3, from: -1, to: 2 },
  { name: "s3b", kind: "shake", strength: 3, from: -1, to: 0 },
  { name: "s3c", kind: "shake", strength: 3, from: -1, to: 3 },
  { name: "b1a", kind: "boost", strength: 1, from: -1, to: 2 },
  { name: "b1b", kind: "boost", strength: 1, from: -1, to: 4 },
  { name: "b2a", kind: "boost", strength: 2, from: -1, to: 0 },
  { name: "b2b", kind: "boost", strength: 2, from: -1, to: 3 },
  { name: "b3a", kind: "boost", strength: 3, from: -1, to: 1 },
  { name: "b3b", kind: "boost", strength: 3, from: -1, to: 4 },
];

export interface SceneArt {
  readonly id: string;
  readonly name: string;
  /** Frames of each section of SECTIONS, by name (the same in every scene). */
  readonly frames: Readonly<Record<string, number>>;
  /** Frames of each section (d0, d1, ...) of the scene's drift file. */
  readonly drifts: readonly number[];
}

export const SCENES: readonly SceneArt[] = [
  { id: "cabin", name: "Pine Cabin", frames: { arrive: 200, s1a0: 200, s1b0: 200, s1a1: 200, s1b1: 200, s1a2: 200, s1b2: 200, s1a3: 200, s1b3: 200, s1a4: 200, s1b4: 200, s2a: 300, s2b: 300, s2c: 300, s3a: 350, s3b: 350, s3c: 350, b1a: 200, b1b: 200, b2a: 300, b2b: 300, b3a: 350, b3b: 350 }, drifts: [232, 230, 160, 220, 166, 261, 202, 220] },
  { id: "snowman", name: "Snowman", frames: { arrive: 200, s1a0: 200, s1b0: 200, s1a1: 200, s1b1: 200, s1a2: 200, s1b2: 200, s1a3: 200, s1b3: 200, s1a4: 200, s1b4: 200, s2a: 300, s2b: 300, s2c: 300, s3a: 350, s3b: 350, s3c: 350, b1a: 200, b1b: 200, b2a: 300, b2b: 300, b3a: 350, b3b: 350 }, drifts: [173, 210, 215, 207, 188, 160, 186, 220] },
  { id: "pond", name: "Frozen Pond", frames: { arrive: 200, s1a0: 200, s1b0: 200, s1a1: 200, s1b1: 200, s1a2: 200, s1b2: 200, s1a3: 200, s1b3: 200, s1a4: 200, s1b4: 200, s2a: 300, s2b: 300, s2c: 300, s3a: 350, s3b: 350, s3c: 350, b1a: 200, b1b: 200, b2a: 300, b2b: 300, b3a: 350, b3b: 350 }, drifts: [219, 246, 230, 168, 202, 163, 194, 166] },
  { id: "tree", name: "Lantern Tree", frames: { arrive: 200, s1a0: 200, s1b0: 200, s1a1: 200, s1b1: 200, s1a2: 200, s1b2: 200, s1a3: 200, s1b3: 200, s1a4: 200, s1b4: 200, s2a: 300, s2b: 300, s2c: 300, s3a: 350, s3b: 350, s3c: 350, b1a: 200, b1b: 200, b2a: 300, b2b: 300, b3a: 350, b3b: 350 }, drifts: [174, 193, 192, 195, 231, 218, 161, 288] },
  { id: "ginger", name: "Gingerbread House", frames: { arrive: 200, s1a0: 200, s1b0: 200, s1a1: 200, s1b1: 200, s1a2: 200, s1b2: 200, s1a3: 200, s1b3: 200, s1a4: 200, s1b4: 200, s2a: 300, s2b: 300, s2c: 300, s3a: 350, s3b: 350, s3c: 350, b1a: 200, b1b: 200, b2a: 300, b2b: 300, b3a: 350, b3b: 350 }, drifts: [176, 217, 242, 222, 255, 167, 213, 223] },
  { id: "city", name: "City Skyline", frames: { arrive: 200, s1a0: 200, s1b0: 200, s1a1: 200, s1b1: 200, s1a2: 200, s1b2: 200, s1a3: 200, s1b3: 200, s1a4: 200, s1b4: 200, s2a: 300, s2b: 300, s2c: 300, s3a: 350, s3b: 350, s3c: 350, b1a: 200, b1b: 200, b2a: 300, b2b: 300, b3a: 350, b3b: 350 }, drifts: [199, 167, 194, 230, 227, 210, 217, 178] },
];
