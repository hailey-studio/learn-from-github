import { describe, expect, it } from "vitest";
import { computeTrends } from "../trends";
import { repo, week } from "./fixtures";

describe("computeTrends", () => {
  it("works with a single week (no deltas, no returning repos)", () => {
    const w = week("2026-W48", [
      repo("a/x", { category: "cli", language: "Go", difficulty: 1, techs: ["Cobra"] }),
      repo("b/y", { category: "cli", language: "Rust", difficulty: 2 }),
      repo("c/z", { category: "web-app", language: "TypeScript", difficulty: 5, techs: ["React", "Cobra"] }),
    ]);
    const t = computeTrends([w]);
    expect(t.prev).toBeNull();
    expect(t.weeks).toEqual(["2026-W48"]);
    expect(t.categories.map((c) => [c.key, c.count, c.delta])).toEqual([
      ["cli", 2, null],
      ["web-app", 1, null],
    ]);
    expect(t.categories[0].share).toBeCloseTo(2 / 3);
    expect(t.difficulty).toEqual([1, 1, 0, 0, 1]);
    expect(t.beginnerFriendly).toBe(2);
    expect(t.techs[0]).toMatchObject({ name: "Cobra", count: 2, prevCount: null, isNew: false }); // languages excluded
    expect(t.techs.map((x) => x.name)).not.toContain("Go");
    expect(t.returning).toEqual([]);
    expect(t.heatmap).toEqual([
      { key: "cli", counts: [2] },
      { key: "web-app", counts: [1] },
    ]);
  });

  it("computes week-over-week deltas, new tech and returning repos", () => {
    const older = week("2026-W47", [repo("a/x", { category: "cli" }), repo("q/q", { category: "cli" })]);
    const newer = week("2026-W48", [
      repo("a/x", { category: "cli", techs: ["Vite"] }),
      repo("n/n", { category: "ai-agent" }),
      repo("m/m", { category: "ai-agent" }),
      repo("k/k", { category: "ai-agent" }),
    ]);
    const t = computeTrends([newer, older]);
    expect(t.weeks).toEqual(["2026-W47", "2026-W48"]); // oldest → newest
    const by = Object.fromEntries(t.categories.map((c) => [c.key, c]));
    expect(by["ai-agent"].delta).toBe(75); // 3/4 now vs 0/2 before
    expect(by["cli"].delta).toBe(-75); // 1/4 now vs 2/2 before
    expect(t.techs.find((x) => x.name === "Vite")).toMatchObject({ prevCount: 0, isNew: true });
    expect(t.returning).toEqual([{ id: "a/x", owner: "a", name: "x", weeks: ["2026-W47", "2026-W48"] }]);
    expect(t.heatmap.find((h) => h.key === "cli")?.counts).toEqual([2, 1]);
  });

  it("refuses an empty history", () => {
    expect(() => computeTrends([])).toThrow();
  });
});
