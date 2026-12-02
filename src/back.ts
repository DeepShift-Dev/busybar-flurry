// The back display (160x80 grey, its right 12 px the bar's own status bar): night or day, the scene, how long since the last shake,
// the counts, and the controls in words. While a shake plays it names the strength and draws a bar that climbs.
import type { Element } from "./screen.ts";

type BackFont = "small" | "bold";

function back(id: string, text: string, font: BackFont, color: string, x: number, y: number): Element {
  return { id, type: "text", display: "back", text, font, color, x, y, align: "top_left" };
}

function box(id: string, x: number, y: number, width: number, height: number, color: string): Element {
  return { id, type: "rectangle", display: "back", x, y, width, height, fill: "solid", fill_colors: [color], border_width: 0, align: "top_left" };
}

/** Text and bar colours: white at four strengths, before the Brightness setting dims them (see `shade`). */
const WHITE = 0xff;
const SOFT = 0xa0;
const DIM = 0x60;
const RULE = 0x40;
const FAINT = 0x30;

/** The left margin, the rows of the layout (their tops), and the help lines' spacing. */
const MARGIN = 4;
const ROW = { title: 2, scene: 12, status: 25, counts: 35, rule: 47, help: 50 } as const;
const HELP_STEP = 9;
/** The rule runs from the margin to just short of the bar's status bar. */
const RULE_WIDTH = 140;

/** The strength bar beside the status line: three steps, each STEP apart, the tallest 8 px. */
const METER_X = 116;
const METER_Y = ROW.status + 2;
const STEP = 9;
const METER_W = 7;

export interface BackView {
  readonly scene: string;
  /** Night or day in the globe: the title says which. */
  readonly night: boolean;
  /** "Shaken 4 min ago", or what the globe is doing while it shakes ("Wild shake!"). */
  readonly status: string;
  readonly counts: string;
  /** While a shake plays: its strength, 1 to 3, drawn as a three-step bar; 0 shows no bar. */
  readonly strength: number;
  /** The Brightness setting, in percent: the back display dims with the front (it faces the owner in a dark room). */
  readonly light: number;
}

/** The controls, in the shared form: presses, then turns, then Back. Three lines, so "again: harder" keeps its place. */
export const HELP_LINES: readonly string[] = ["START: SHAKE, AGAIN: HARDER", "OK: DAY OR NIGHT   TURN: NEW SCENE", "BACK: LEAVE"];

/** White at this strength, dimmed by the Brightness setting, as #RRGGBBAA. */
export function shade(alpha: number, light: number): string {
  const value = Math.max(1, Math.round((alpha * Math.max(0, Math.min(100, light))) / 100));
  return `#FFFFFF${value < 16 ? "0" : ""}${value.toString(16).toUpperCase()}`;
}

/** The scene, the shakes, and the controls in words, under a rule. */
export function backOf(view: BackView): Element[] {
  const c = (alpha: number): string => shade(alpha, view.light);
  const elements: Element[] = [
    back("b_title", view.night ? "FLURRY: GLOBE AT NIGHT" : "FLURRY: GLOBE BY DAY", "small", c(DIM), MARGIN, ROW.title),
    back("b_scene", view.scene, "bold", c(WHITE), MARGIN, ROW.scene),
    back("b_status", view.status, "small", c(SOFT), MARGIN, ROW.status),
    back("b_count", view.counts, "small", c(DIM), MARGIN, ROW.counts),
    box("b_rule", MARGIN, ROW.rule, RULE_WIDTH, 1, c(RULE)),
    ...HELP_LINES.map((line, k) => back(`b_h${k}`, line, "small", c(SOFT), MARGIN, ROW.help + HELP_STEP * k)),
  ];
  if (view.strength > 0) {
    // Three steps that climb, taller each: colour is not the only signal.
    for (let k = 1; k <= 3; k += 1) {
      const height = 2 + 2 * k;
      elements.push(box(`b_m${k}`, METER_X + (k - 1) * STEP, METER_Y + 6 - height, METER_W, height, c(k <= view.strength ? WHITE : FAINT)));
    }
  }
  return elements;
}
