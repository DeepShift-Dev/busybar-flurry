// The BUSY Bar's buttons on the front display: their pictures for the first-launch cards, and their names in button
// blue wherever words say which control to use.
//
// Pictures: the buttons drawn the way they look from above. The patterns
// are the shared button patterns (START_12, OK_11 and BACK_7): Start/Pause is a
// wide plate whose front edge is the longest, OK is the round wheel, Back a small round button. Each is one
// xpmbitmap element in the icon's place, on the left of the card.
import type { Element } from "./screen.ts";

/** The colour of a control's name on the front display ("Start", "OK", "Back", "Turn", "Hold OK"): blue for info. */
export const BUTTON_BLUE = "#66CCFFFF";

/** Which button a card is about, and how: the wheel turned, pressed or held; Start/Pause pressed or held. */
export type Button = "turn" | "start" | "holdStart" | "ok" | "hold" | "back";

const START = ["..########..", ".##########.", "############", "############", "############"];
const WHEEL = [
  "...#####...",
  "..#.....#..",
  ".#.......#.",
  "#...ooo...#",
  "#..ooooo..#",
  "#..ooooo..#",
  "#..ooooo..#",
  "#...ooo...#",
  ".#.......#.",
  "..#.....#..",
  "...#####...",
];
const BACK = ["..###..", ".#*###.", "#**####", "#*****#", "#**####", ".#*###.", "..###.."];

/** The button's grey, the soft white of the words beside it. */
const BODY = "#B0B0B0";
const LIT = "#FFFFFF";
const HELD = "#FFB020";

/** Rows, letters' colours, and where the picture sits so that it is centred in the 12x16 corner left of the words. */
const PICTURES: Record<Button, { rows: string[]; colors: Record<string, string>; x: number; y: number }> = {
  // Turning: the ring is what moves, so it is the lit part.
  turn: { rows: WHEEL, colors: { "#": LIT, o: BODY }, x: 1, y: 2 },
  start: { rows: START, colors: { "#": BODY }, x: 1, y: 5 },
  // Holding Start/Pause lights the plate amber, the same amber as a held OK.
  holdStart: { rows: START, colors: { "#": HELD }, x: 1, y: 5 },
  // Pressing the wheel lights its centre; holding it lights it amber, the colour of what is being changed.
  ok: { rows: WHEEL, colors: { "#": BODY, o: LIT }, x: 1, y: 2 },
  hold: { rows: WHEEL, colors: { "#": BODY, o: HELD }, x: 1, y: 2 },
  back: { rows: BACK, colors: { "#": BODY, "*": LIT }, x: 3, y: 4 },
};

/** The picture of a button, as an XPM2 bitmap with a clear background. */
export function buttonPicture(button: Button, id = "h_btn", z_index?: number): Element {
  const { rows, colors, x, y } = PICTURES[button];
  const letters = Object.keys(colors);
  const data = [
    "! XPM2",
    `${rows[0].length} ${rows.length} ${letters.length + 1} 1`,
    ". c none",
    ...letters.map((letter) => `${letter} c ${colors[letter]}`),
    ...rows,
  ].join("\n");
  const picture: Element = { id, type: "xpmbitmap", data, x, y, align: "top_left" };
  return z_index === undefined ? picture : { ...picture, z_index };
}

/**
 * Advance of each printable letter (codes 32 to 126) in the BUSY Bar's `small` font, from busy-lib's font map
 * (tests/back.test.ts checks it against the map). A line is as wide as its letters' advances, less 1.
 */
const SMALL_ADVANCE = "22464552334423234344444444234444555555555245465555554546444333444444443442342644443434464444245";

/** How far a line in the `small` font moves the next one along: the sum of its letters' advances. */
export function advance(value: string): number {
  let sum = 0;
  for (let i = 0; i < value.length; i += 1) sum += Number(SMALL_ADVANCE[value.charCodeAt(i) - 32] ?? 4);
  return sum;
}

/** The names of the controls as the bar labels them, longest first so that "Hold OK" wins over "OK". */
const CONTROL = /\b(?:Hold Start|Hold OK|Start\/Pause|Start|OK|Back|Turn)\b/;

/** A line cut into its parts: each control's name, and the words between. */
export function controlParts(value: string): { text: string; control: boolean }[] {
  const parts: { text: string; control: boolean }[] = [];
  let rest = value;
  for (let hit = CONTROL.exec(rest); hit !== null; hit = CONTROL.exec(rest)) {
    if (hit.index > 0) parts.push({ text: rest.slice(0, hit.index), control: false });
    parts.push({ text: hit[0], control: true });
    rest = rest.slice(hit.index + hit[0].length);
  }
  if (rest !== "") parts.push({ text: rest, control: false });
  return parts;
}

/**
 * A line of `small` text on the front display with every control's name in button blue and the rest in `color`:
 * one text element per part, side by side on the same line, under ids `id`, `id_1`, `id_2`... A space that starts a
 * part is left as room instead, as the bar may not draw a leading space.
 */
export function buttonLine(
  id: string,
  value: string,
  color: string,
  x: number,
  y: number,
  align: "top_left" | "bottom_left",
  z_index?: number,
): Element[] {
  const out: Element[] = [];
  let at = x;
  controlParts(value).forEach((part, i) => {
    const trimmed = part.text.replace(/^ +/, "");
    at += advance(part.text.slice(0, part.text.length - trimmed.length));
    if (trimmed === "") return;
    const word = trimmed.replace(/ +$/, "");
    const element: Element = { id: i === 0 ? id : `${id}_${i}`, type: "text", text: word, font: "small", color: part.control ? BUTTON_BLUE : color, x: at, y, align };
    out.push(z_index === undefined ? element : { ...element, z_index });
    at += advance(trimmed);
  });
  return out;
}
