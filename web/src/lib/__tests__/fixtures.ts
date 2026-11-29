import type { Repo, Tech, Week } from "../types";

const bi = <T,>(x: T) => ({ zh: x, en: x });

export function repo(id: string, opts: Partial<Omit<Repo, "guide">> & { category?: string; difficulty?: number; techs?: string[] } = {}): Repo {
  const [owner, name] = id.split("/");
  const stack: Tech[] = [
    ...(opts.language ? [{ name: opts.language, kind: "language", evidence: "GitHub language" }] : []),
    ...(opts.techs ?? []).map((t) => ({ name: t, kind: "frontend", evidence: `package.json: ${t}` })),
  ];
  return {
    id,
    owner,
    name,
    url: `https://github.com/${id}`,
    source: "github_trending",
    rank: 1,
    description: "",
    language: null,
    stars: 100,
    forks: 1,
    stars_period: 10,
    topics: [],
    readme_excerpt: "",
    ...opts,
    stack,
    guide: {
      category: opts.category ?? "devtool",
      difficulty: opts.difficulty ?? 3,
      hours: bi("1 周"),
      one_liner: { zh: `${id} 一句话`, en: `${id} in one line` },
      why_it_matters: bi(""),
      how_it_works: bi([]),
      learn: bi([]),
      build_plan: bi([]),
      starter_stack: bi([]),
      resume_line: bi(""),
      twist_ideas: bi([]),
      analyzer: "rules",
    },
  };
}

export function week(id: string, repos: Repo[]): Week {
  return {
    week: id,
    since: "weekly",
    sources: ["github_trending"],
    generated_at: "2026-11-29T00:00:00+00:00",
    summary: { categories: {}, languages: {}, techs: [], total_new_stars: 0 },
    repos: repos.map((r, i) => ({ ...r, rank: i + 1 })),
  };
}
