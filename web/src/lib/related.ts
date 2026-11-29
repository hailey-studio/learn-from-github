/** "You might also like" for a repo page. Pure functions so they're easy to test. */
import type { Repo, Week } from "./types";

export type Related = { repo: Repo; week: string; sameCategory: boolean; sharedTech: string[]; score: number };

const techs = (r: Repo) => new Set(r.stack.filter((t) => t.kind !== "language").map((t) => t.name));

/**
 * Score every other repo: same category +3, each shared (non-language) technology +1 (max 3),
 * same language +1. Keeps repos with score ≥ 2 so a lone shared language isn't enough.
 * Ties go to the newer week, then the better rank.
 * @param weeks newest first; a repo seen in several weeks counts once, at its newest appearance.
 */
export function relatedRepos(target: Repo, weeks: Week[], n = 3): Related[] {
  const mine = techs(target);
  const seen = new Set<string>([target.id.toLowerCase()]);
  const out: (Related & { order: number })[] = [];
  weeks.forEach((w, wi) => {
    for (const r of w.repos) {
      const id = r.id.toLowerCase();
      if (seen.has(id)) continue;
      seen.add(id);
      const sameCategory = r.guide.category === target.guide.category;
      const sharedTech = [...techs(r)].filter((t) => mine.has(t));
      const sameLang = !!r.language && r.language === target.language;
      const score = (sameCategory ? 3 : 0) + Math.min(sharedTech.length, 3) + (sameLang ? 1 : 0);
      if (score >= 2) out.push({ repo: r, week: w.week, sameCategory, sharedTech, score, order: wi * 1000 + r.rank });
    }
  });
  return out
    .sort((a, b) => b.score - a.score || a.order - b.order)
    .slice(0, n)
    .map(({ repo, week, sameCategory, sharedTech, score }) => ({ repo, week, sameCategory, sharedTech, score }));
}

/** Previous / next repo in the same week, by rank. */
export function neighbors(target: Repo, week: Week): { prev: Repo | null; next: Repo | null } {
  const list = [...week.repos].sort((a, b) => a.rank - b.rank);
  const i = list.findIndex((r) => r.id === target.id);
  return { prev: i > 0 ? list[i - 1] : null, next: i >= 0 && i < list.length - 1 ? list[i + 1] : null };
}

/**
 * Easier projects to warm up with before tackling `target`: lower difficulty, and either the same category
 * or at least one shared technology. Easiest first, then most related, then newest week / best rank.
 */
export function easierAlternatives(target: Repo, weeks: Week[], n = 3): Related[] {
  return relatedRepos(target, weeks, Infinity)
    .filter((x) => x.repo.guide.difficulty < target.guide.difficulty && (x.sameCategory || x.sharedTech.length > 0))
    .sort((a, b) => a.repo.guide.difficulty - b.repo.guide.difficulty || b.score - a.score)
    .slice(0, n);
}
