import { describe, expect, it } from "vitest";
import { CATEGORY, LANGS, isLang, t } from "../i18n";

describe("i18n", () => {
  it("has the same keys and value types in every language", () => {
    const [zh, en] = LANGS.map((l) => t(l) as unknown as Record<string, unknown>);
    expect(Object.keys(en).sort()).toEqual(Object.keys(zh).sort());
    for (const k of Object.keys(zh)) expect(typeof en[k], k).toBe(typeof zh[k]);
  });

  it("has no empty strings", () => {
    for (const l of LANGS) {
      for (const [k, v] of Object.entries(t(l))) if (typeof v === "string") expect(v.trim(), `${l}.${k}`).not.toBe("");
    }
  });

  it("labels every category in both languages with a hex color", () => {
    for (const [k, c] of Object.entries(CATEGORY)) {
      expect(c.zh && c.en, k).toBeTruthy();
      expect(c.color, k).toMatch(/^#[0-9a-f]{6}$/i);
    }
  });

  it("knows its languages", () => {
    expect(isLang("zh") && isLang("en")).toBe(true);
    expect(isLang("fr")).toBe(false);
  });

  it("formats trending-list badges", () => {
    expect(t("zh").onList("all")).toBe("总榜");
    expect(t("en").onList("python")).toBe("Python trending");
    expect(t("zh").onList("hn")).toBe("Show HN");
  });
});
