// The BUSY Bar's small font, read from busy-lib's own font map (only here, in the tests: it is not bundled).
import { readFileSync } from "node:fs";

export function smallWidths(): Map<string, number> {
  const url = new URL("../node_modules/@busy-app/busy-lib/dist/Utils/font/maps/small.json", import.meta.url);
  const font = JSON.parse(readFileSync(url, "utf8")).fonts.small as { runs: number[]; firstCode: number };
  const table = new Map<string, number>();
  let prev = font.firstCode;
  for (let i = 0; i < font.runs.length; i += 5) {
    const first = prev + font.runs[i];
    const last = first + font.runs[i + 1];
    for (let c = Math.max(first, 32); c <= Math.min(last, 126); c += 1) table.set(String.fromCharCode(c), font.runs[i + 2]);
    prev = last;
  }
  return table;
}
export const SMALL = smallWidths();
/** A line's width in px: its letters' advances, less 1. */
export const width = (text: string): number => [...text].reduce((sum, letter) => sum + (SMALL.get(letter) ?? 3), 0) - 1;
