import { describe, expect, it } from "vitest";
import { haystack, matches } from "../search";
import { repo } from "./fixtures";

describe("search", () => {
  const r = repo("Acme/RocketDB", {
    description: "A tiny database",
    language: "Rust",
    category: "infra",
    techs: ["Tokio"],
    topics: ["storage"],
  });
  const hay = haystack(r);

  it("matches name, description, language, tech, topic and both category labels", () => {
    for (const q of ["rocketdb", "acme", "TINY", "rust", "tokio", "storage", "基础设施", "infrastructure"]) {
      expect(matches(hay, q), q).toBe(true);
    }
  });

  it("needs every term, ignores extra whitespace, and matches everything when empty", () => {
    expect(matches(hay, "  rust   tokio ")).toBe(true);
    expect(matches(hay, "rust python")).toBe(false);
    expect(matches(hay, "")).toBe(true);
  });
});
