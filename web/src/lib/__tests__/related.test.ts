import { describe, expect, it } from "vitest";
import { neighbors, relatedRepos } from "../related";
import { repo, week } from "./fixtures";

describe("relatedRepos", () => {
  const target = repo("me/app", { category: "web-app", language: "TypeScript", techs: ["React", "Vite"] });
  const w = week("2026-W48", [
    target,
    repo("a/same-cat", { category: "web-app" }), // 3
    repo("b/shared", { category: "cli", techs: ["React", "Vite", "Zod"] }), // 2
    repo("c/lang-only", { category: "cli", language: "TypeScript" }), // 1 → dropped
    repo("d/best", { category: "web-app", language: "TypeScript", techs: ["React"] }), // 3+1+1
  ]);

  it("ranks by score, explains why, and drops weak matches", () => {
    const out = relatedRepos(target, [w]);
    expect(out.map((x) => [x.repo.id, x.score])).toEqual([
      ["d/best", 5],
      ["a/same-cat", 3],
      ["b/shared", 2],
    ]);
    expect(out[0]).toMatchObject({ sameCategory: true, sharedTech: ["React"] });
  });

  it("never suggests the repo itself and counts a repo once across weeks", () => {
    const older = week("2026-W47", [repo("d/best", { category: "web-app" }), repo("ME/APP", { category: "web-app" })]);
    const out = relatedRepos(target, [w, older], 10);
    const ids = out.map((x) => x.repo.id.toLowerCase());
    expect(ids).not.toContain("me/app");
    expect(ids.filter((x) => x === "d/best")).toHaveLength(1);
    expect(out.find((x) => x.repo.id === "d/best")?.week).toBe("2026-W48"); // newest appearance wins
  });

  it("finds previous / next by rank", () => {
    const [first, second, third] = w.repos;
    expect(neighbors(first, w)).toEqual({ prev: null, next: second });
    expect(neighbors(second, w)).toEqual({ prev: first, next: third });
    expect(neighbors(w.repos[4], w).next).toBeNull();
  });
});
