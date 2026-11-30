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

describe("isBeginnerFriendly", () => {
  it("is difficulty ≤ 2", async () => {
    const { isBeginnerFriendly } = await import("../../components/RepoGrid");
    expect([1, 2, 3].map((d) => isBeginnerFriendly(repo("a/b", { difficulty: d })))).toEqual([true, true, false]);
  });
});

describe("latinOnly (social card text)", () => {
  it("keeps the English part of bilingual descriptions and drops emoji", async () => {
    const { latinOnly } = await import("../og");
    expect(latinOnly("🧠 两小时从 0 训出你的 64M 大模型。Train your own 64M LLM from scratch in 2 hours.")).toBe(
      "Train your own 64M LLM from scratch in 2 hours.",
    );
    expect(latinOnly("LLM 驱动的多市场股票智能分析系统。 LLM-powered multi-market stock analysis")).toBe(
      "LLM-powered multi-market stock analysis",
    );
    expect(latinOnly("Plain English — stays as is")).toBe("Plain English — stays as is");
  });
});
