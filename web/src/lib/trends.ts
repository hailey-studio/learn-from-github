/** Cross-week statistics for the /trends page. Pure functions over Week[] (newest first) so they're easy to test. */
import type { Repo, Week } from "./types";

export type Share = {
  key: string;
  count: number;
  share: number; // 0..1 of the week's repos
  prevShare: number | null; // null when there is no previous week
  delta: number | null; // share - prevShare, in percentage points (0..100 scale)
  newStars: number;
};

export type TechRow = { name: string; count: number; prevCount: number | null; isNew: boolean };
export type Returning = { id: string; owner: string; name: string; weeks: string[] };

export type Trends = {
  latest: Week;
  prev: Week | null;
  weeks: string[]; // oldest → newest, at most `span`
  categories: Share[];
  languages: Share[];
  techs: TechRow[];
  difficulty: number[]; // index 0..4 = difficulty 1..5, latest week
  beginnerFriendly: number; // difficulty ≤ 2, latest week
  heatmap: { key: string; counts: number[] }[]; // per category, aligned with `weeks`
  returning: Returning[];
};

const pp = (x: number) => Math.round(x * 1000) / 10; // share → percentage points with one decimal

function shares(latest: Repo[], prev: Repo[] | null, keyOf: (r: Repo) => string | null): Share[] {
  const count = (list: Repo[]) => {
    const m = new Map<string, { n: number; stars: number }>();
    for (const r of list) {
      const k = keyOf(r);
      if (!k) continue;
      const e = m.get(k) ?? { n: 0, stars: 0 };
      e.n += 1;
      e.stars += r.stars_period;
      m.set(k, e);
    }
    return m;
  };
  const now = count(latest);
  const before = prev ? count(prev) : null;
  return [...now.entries()]
    .map(([key, { n, stars }]) => {
      const share = n / latest.length;
      const prevShare = before && prev ? (before.get(key)?.n ?? 0) / Math.max(prev.length, 1) : null;
      return { key, count: n, share, prevShare, delta: prevShare === null ? null : pp(share - prevShare), newStars: stars };
    })
    .sort((a, b) => b.count - a.count || b.newStars - a.newStars || a.key.localeCompare(b.key));
}

function techCounts(repos: Repo[]): Map<string, number> {
  const m = new Map<string, number>();
  for (const r of repos) {
    for (const name of new Set(r.stack.filter((t) => t.kind !== "language").map((t) => t.name))) {
      m.set(name, (m.get(name) ?? 0) + 1);
    }
  }
  return m;
}

/** @param weeks newest first (as data/index.json lists them) */
export function computeTrends(weeks: Week[], span = 12): Trends {
  if (!weeks.length) throw new Error("computeTrends needs at least one week");
  const [latest, prev = null] = weeks;
  const window = weeks.slice(0, span).reverse();

  const now = techCounts(latest.repos);
  const before = prev ? techCounts(prev.repos) : null;
  const techs = [...now.entries()]
    .map(([name, count]) => {
      const prevCount = before ? before.get(name) ?? 0 : null;
      return { name, count, prevCount, isNew: prevCount === 0 };
    })
    .sort((a, b) => b.count - a.count || a.name.localeCompare(b.name))
    .slice(0, 16);

  const difficulty = [0, 0, 0, 0, 0];
  for (const r of latest.repos) difficulty[Math.min(Math.max(r.guide.difficulty, 1), 5) - 1] += 1;

  const catKeys = new Set(window.flatMap((w) => w.repos.map((r) => r.guide.category)));
  const heatmap = [...catKeys]
    .map((key) => ({ key, counts: window.map((w) => w.repos.filter((r) => r.guide.category === key).length) }))
    .sort((a, b) => b.counts[b.counts.length - 1] - a.counts[a.counts.length - 1] || sum(b.counts) - sum(a.counts));

  const seen = new Map<string, Returning>();
  for (const w of [...weeks].reverse()) {
    for (const r of w.repos) {
      const e = seen.get(r.id) ?? { id: r.id, owner: r.owner, name: r.name, weeks: [] };
      if (!e.weeks.includes(w.week)) e.weeks.push(w.week);
      seen.set(r.id, e);
    }
  }
  const returning = [...seen.values()]
    .filter((e) => e.weeks.length > 1)
    .sort((a, b) => b.weeks.length - a.weeks.length || a.id.localeCompare(b.id));

  return {
    latest,
    prev,
    weeks: window.map((w) => w.week),
    categories: shares(latest.repos, prev?.repos ?? null, (r) => r.guide.category),
    languages: shares(latest.repos, prev?.repos ?? null, (r) => r.language).slice(0, 10),
    techs,
    difficulty,
    beginnerFriendly: difficulty[0] + difficulty[1],
    heatmap,
    returning,
  };
}

const sum = (xs: number[]) => xs.reduce((a, b) => a + b, 0);
