/** WCAG AA contrast for the text colors we actually put on our backgrounds. */
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { CATEGORY } from "../i18n";

const css = readFileSync(join(__dirname, "../../app/globals.css"), "utf8");
const token = (name: string) => {
  const m = css.match(new RegExp(`--color-${name}:\\s*(#[0-9a-fA-F]{6})`));
  if (!m) throw new Error(`missing --color-${name}`);
  return m[1];
};

function luminance(hex: string) {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
  const f = (c: number) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
  return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
}
export const contrast = (a: string, b: string) => {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
};

const BACKGROUNDS = ["bg", "surface", "surface-2"];
const TEXT = ["ink", "muted", "faint", "accent", "accent-2"];

describe("color contrast (WCAG AA, 4.5:1 for normal text)", () => {
  it("knows the formula", () => {
    expect(contrast("#000000", "#ffffff")).toBeCloseTo(21);
  });

  for (const fg of TEXT) {
    for (const bg of BACKGROUNDS) {
      it(`${fg} on ${bg}`, () => {
        expect(contrast(token(fg), token(bg))).toBeGreaterThanOrEqual(4.5);
      });
    }
  }

  it("category tag text on cards", () => {
    for (const [k, c] of Object.entries(CATEGORY)) expect(contrast(c.color, token("surface")), k).toBeGreaterThanOrEqual(4.5);
  });

  it("primary button text", () => {
    expect(contrast(token("bg"), token("accent"))).toBeGreaterThanOrEqual(4.5);
  });
});
