// Flurry: six snow globes in a row on a table, each a tiny scene under glass that you shake.
//
//   Start   shake: the scene jolts, the snow lifts off and slowly settles. Again within 2.5 s: harder, up to wild
//   Wheel   the next or the previous scene: the view zooms out to the globes on a table, slides along, zooms in
//   OK      day or night: the sky under the globe fades from one to the other
//   Back    leave (during the tips: put them away)
//
// Every bit of motion is an animation the BUSY Bar plays by itself (tools/make_art.py draws them): the app only
// names files and sections. The globe and the move between scenes are src/playback.ts; the globe leaves its sky
// see-through, and the sky is a layer of its own under it (src/sky.ts). This file wires the parts together: what each
// control does, what is saved, and what a frame holds.
import { device } from "@shared/device";
import manifest from "./appmeta/manifest.json";
import { SCENES, SKY_FADE_FRAMES } from "./art.ts";
import { backOf } from "./back.ts";
import { DEFAULTS, watchConfig, type Config } from "./config.ts";
import { createDrift } from "./drift.ts";
import { blinkOf, dimmerOf, driftOf, fallOf, globeOf, hintOf, moveOf, skyOf } from "./front.ts";
import { countText, counted, doingText, FRAME_MS, sinceText } from "./globe.ts";
import { createHints } from "./hints.ts";
import { decode, type Intent } from "./input.ts";
import { createPlayback } from "./playback.ts";
import { createScreen, type Element } from "./screen.ts";
import { createSky } from "./sky.ts";
import { createPlayer } from "./sound.ts";
import { hintSeen, markHintSeen, saveNight, saveScene, saveStats, savedNight, savedScene, savedStats, type Stats } from "./store.ts";
import { createThrottle } from "./throttle.ts";
import { createTimer } from "./timer.ts";

const APP = manifest.id;

/** The back display's "Shaken 4 min ago" is brought up to date this often. */
const BACK_EVERY_MS = 15000;
/** Controls used before the settings are read are kept, this many at most, and used once they are. */
const EARLY_PRESSES = 8;
const MINUTE_MS = 60000;

function main(): void {
  const report = (err: unknown): void => console.error(`${APP}: ${err instanceof Error ? err.message : String(err)}`);
  const attempt = (write: () => void): void => {
    try {
      write();
    } catch (err) {
      report(err);
    }
  };

  const screen = createScreen(APP, device, report);
  const player = createPlayer(APP, report);
  const autoTimer = createTimer();
  const backTimer = createTimer();

  let config: Config = DEFAULTS;
  /** False until the settings are known; the globe starts then. */
  let ready = false;
  let stopped = false;
  let stats: Stats = savedStats();
  let statsDirty = false;
  /** Controls used before the settings were read. */
  const early: Intent[] = [];

  const draw = (led?: string): void => {
    if (!ready || stopped) return;
    const now = Date.now();
    const scene = globe.scene;
    const shaking = globe.shaking(now);
    const frame: Element[] = backOf({
      scene: scene.name,
      night: sky.night,
      status: shaking !== null ? doingText(shaking) : sinceText(stats.last, now),
      counts: countText(stats, new Date(now)),
      strength: shaking !== null && (shaking.kind === "shake" || shaking.kind === "boost") ? shaking.strength : 0,
      light: config.light,
    });
    const { moving, playing } = globe;
    if (moving !== null) frame.push(moveOf(moving.night, moving.from, moving.by, globe.moves));
    else {
      frame.push(skyOf(scene.id, sky.section, sky.turn, !sky.fading));
      if (playing !== null) frame.push(globeOf(scene.id, playing.section, globe.turn, playing.kind === "idle"));
    }
    if (globe.resting() && config.between === "snow") frame.push(fallOf(scene.id));
    else if (globe.resting() && drift.section !== null) frame.push(driftOf(scene.id, drift.section, drift.turn));
    if (hints.card !== null) frame.push(...hintOf(hints.card));
    const dimmer = dimmerOf(config.light);
    if (dimmer !== null) frame.push(dimmer);
    screen.show(frame, led);
  };

  const globe = createPlayback(Math.max(0, SCENES.findIndex((s) => s.id === savedScene())), draw);
  const sky = createSky(savedNight(), SKY_FADE_FRAMES * FRAME_MS, () => draw());
  const hints = createHints(() => draw(), { seen: hintSeen, markSeen: markHintSeen }, report);
  const drift = createDrift(() => globe.scene.drifts, () => globe.resting() && config.between === "flake", () => draw());

  /** Writes what changed: the scene, night or day, and the counts each on their own, so one failure cannot cost the
   * others. Through the throttle: the first change at once (a BUSY session can close the app without a word), then at
   * most every 2 s. */
  const saver = createThrottle(() => {
    attempt(() => saveScene(globe.scene.id));
    attempt(() => saveNight(sky.night));
    if (!statsDirty) return;
    attempt(() => {
      saveStats(stats);
      statsDirty = false;
    });
  });

  /** A shake: by Start (harder if it follows the last press closely), or by itself (gentle, silent, uncounted). */
  const shake = (byItself: boolean): void => {
    const now = Date.now();
    const strength = globe.strengthNow(!byItself, now);
    let led: string | undefined;
    if (!byItself) {
      stats = counted(stats, new Date(now));
      statsDirty = true;
      saver.touch();
      if (config.sound) player.shake(strength);
      if (config.lights) led = blinkOf(strength);
    }
    drift.stop();
    globe.shake(strength, !byItself, led);
  };

  /** OK: night or day. The choice is kept at once; the sky fades there over a second. */
  const toggleSky = (): void => {
    sky.toggle();
    saver.touch();
  };

  /** The wheel: the move to the next or the previous globe on the table. A fade of the sky is finished at once: the
   * move shows the sky chosen. */
  const turnTo = (by: 1 | -1): void => {
    drift.stop();
    sky.settle();
    globe.turnTo(by, sky.night);
    saver.touch();
  };

  const planAuto = (): void => {
    autoTimer.cancel();
    if (config.auto <= 0) return;
    autoTimer.start(config.auto * MINUTE_MS, () => {
      if (globe.resting()) shake(true);
      planAuto();
    });
  };

  const planBack = (): void => {
    backTimer.start(BACK_EVERY_MS, () => {
      draw();
      planBack();
    });
  };

  /** What a control does once the globe runs. During the tips, a control only moves them on one card. */
  const act = (intent: Intent): void => {
    if (hints.active) {
      hints.step(intent.kind === "turn");
      return;
    }
    // During the move between scenes every control but Back is ignored (one turn sends several clicks: one turn,
    // one globe).
    if (globe.moving !== null) return;
    if (intent.kind === "turn") turnTo(intent.by);
    else if (intent.kind === "shake") shake(false);
    else toggleSky();
  };

  /** Back during the tips: put them away and stay. The bar may have cleared the app's elements on that Back, so the
   * screen forgets what it showed and the section playing starts again from its first frame. */
  const putTipsAway = (): void => {
    hints.end();
    screen.reset();
    sky.settle();
    globe.restart();
    draw();
  };

  const stopWatching = watchConfig((loaded) => {
    const first = !ready;
    const autoChanged = loaded.auto !== config.auto;
    config = loaded;
    ready = true;
    if (first) {
      globe.arrive();
      hints.start(config.tipsAlways);
      planAuto();
      planBack();
      for (const intent of early.splice(0)) act(intent);
      return;
    }
    if (autoChanged) planAuto();
    if (config.between !== "flake") drift.stop();
    draw();
  }, report);

  const leave = (): void => {
    stopped = true;
    saver.flush();
    for (const timer of [autoTimer, backTimer]) timer.cancel();
    globe.close();
    hints.close();
    sky.close();
    drift.close();
    stopWatching();
    player.stop();
    screen.close();
    // Not from inside the handler: with nothing else left, the unbind ends the app while this still runs.
    setTimeout(unbind, 0);
  };

  const unbind = listen("input", (event) => {
    const intent = decode(event);
    if (stopped || intent === null) return;
    if (intent.kind === "leave") {
      if (ready && hints.active) putTipsAway();
      else leave();
      return;
    }
    if (!ready) {
      if (early.length < EARLY_PRESSES) early.push(intent);
      return;
    }
    act(intent);
  });
}

main();
