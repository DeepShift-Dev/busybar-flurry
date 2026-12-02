// The front display: the sky, the globe over it, the snow laid over that at rest, the move between scenes, a hint
// card, the dimmer, and the status lights' blink. Sky and globe are animations the BUSY Bar plays by itself: the app only names a file and a section.
import { buttonLine, buttonPicture } from "./buttons.ts";
import type { Card } from "./hints.ts";
import type { Element } from "./screen.ts";

const FRONT_W = 72;
const FRONT_H = 16;
/** What lies over what on the front display. */
const Z = { sky: 1, globe: 2, snow: 3, plate: 4, hint: 5, dimmer: 6 } as const;

function animation(id: string, file: string, section: string, loop: boolean, z: number): Element {
  return { id, type: "animation", path: `animations/${file}.anim`, section, loop, x: 0, y: 0, align: "top_left", z_index: z };
}

/**
 * The globe playing a section of its scene's file. `turn` counts the sections ever started and names the element:
 * a new element starts its section from the first frame, which the same id would not do again once played.
 */
export function globeOf(scene: string, section: string, turn: number, loop: boolean): Element {
  return animation(`g${turn}`, scene, section, loop, Z.globe);
}

/**
 * The sky under the globe, which leaves its sky see-through: night or day as a loop, or a fade between them played
 * once. `turn` names the element, so a fade always starts from its first frame.
 */
export function skyOf(scene: string, section: string, turn: number, loop: boolean): Element {
  return animation(`s${turn}`, `${scene}_sky`, section, loop, Z.sky);
}

/**
 * The move from one scene to the next: the view zooms out to the globes standing in a row on a table, slides to the
 * next globe and zooms in, the whole display played once (move_night or move_day, section n<from> or p<from>). It
 * ends on a frame exactly like the next scene's arrival over its sky, which follow it. `turn` names the element.
 */
export function moveOf(night: boolean, from: number, by: 1 | -1, turn: number): Element {
  return animation(`m${turn}`, night ? "move_night" : "move_day", `${by > 0 ? "n" : "p"}${from}`, false, Z.globe);
}

/** A flake drifting down over the scene at rest; `turn` counts the drifts, for the same reason. */
export function driftOf(scene: string, section: string, turn: number): Element {
  return animation(`d${turn}`, `${scene}_drift`, section, false, Z.snow);
}

/** Soft snow that keeps falling over the scene at rest. */
export function fallOf(scene: string): Element {
  return animation("fall", `${scene}_fall`, "default", true, Z.snow);
}

const hex2 = (n: number): string => {
  const text = Math.max(0, Math.min(255, Math.round(n))).toString(16).toUpperCase();
  return text.length < 2 ? `0${text}` : text;
};

/**
 * Brightness: black, partly see-through, over the whole front display (not each animation's opacity, which would
 * let the layers show through each other). Null at full brightness.
 */
export function dimmerOf(light: number): Element | null {
  if (light >= 100) return null;
  return {
    id: "dimmer",
    type: "rectangle",
    x: 0,
    y: 0,
    width: FRONT_W,
    height: FRONT_H,
    fill: "solid",
    fill_colors: [`#000000${hex2(((100 - light) / 100) * 255)}`],
    border_width: 0,
    align: "top_left",
    z_index: Z.dimmer,
  };
}

/** The status lights' blink for a shake: ice blue, brighter the harder the shake (strength 1 to 3). */
export function blinkOf(strength: number): string {
  return ["#406090FF", "#6890D0FF", "#A0C8FFFF"][Math.max(1, Math.min(3, strength)) - 1];
}

/** Dark enough that a card reads over the globe, light enough that the snow settling behind it shows. */
const PLATE = "#000000C0";

/** A card's second line, what the control does: a soft white, so that blue is left for the names of controls. */
export const CARD_SOFT = "#FFFFFFB0";

/** Where a card's words start: right of the 12x16 corner that holds the button's picture. */
export const CARD_TEXT_X = 15;

/** A hint card over the globe: a dark plate, the button's picture in the corner at the left (above the plate, like
 * the words), the control on the top line, what it does below; each control's name in button blue. */
export function hintOf(card: Card): Element[] {
  const { button, control, effect } = card;
  return [
    { id: "h_plate", type: "rectangle", x: 0, y: 0, width: FRONT_W, height: FRONT_H, fill: "solid", fill_colors: [PLATE], border_width: 0, align: "top_left", z_index: Z.plate },
    buttonPicture(button, "h_btn", Z.hint),
    ...buttonLine("h0", control, "#FFFFFFFF", CARD_TEXT_X, -1, "top_left", Z.hint),
    ...buttonLine("h1", effect, CARD_SOFT, CARD_TEXT_X, FRONT_H + 1, "bottom_left", Z.hint),
  ];
}
