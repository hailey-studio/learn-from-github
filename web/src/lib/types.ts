export type Lang = "zh" | "en";
export type Bi<T> = { zh: T; en: T };

export type Tech = { name: string; kind: string; evidence: string };

export type Guide = {
  category: string;
  difficulty: number;
  hours: Bi<string>;
  one_liner: Bi<string>;
  why_it_matters: Bi<string>;
  how_it_works: Bi<string[]>;
  learn: Bi<string[]>;
  build_plan: Bi<{ title: string; detail: string }[]>;
  starter_stack: Bi<string[]>;
  resume_line: Bi<string>;
  twist_ideas: Bi<string[]>;
  analyzer: string; // "rules" | "claude:<model>" | "deepseek:<model>"
  /** AI analyzers only: a repo-specific project one person can build in 1–2 days. */
  side_project?: { title: string; days: number; pitch: Bi<string>; features: Bi<string[]> } | null;
};

export type Repo = {
  id: string;
  owner: string;
  name: string;
  url: string;
  source: string;
  rank: number;
  description: string;
  language: string | null;
  stars: number;
  forks: number;
  stars_period: number;
  topics: string[];
  stack: Tech[];
  readme_excerpt: string;
  guide: Guide;
  /** Shell commands lifted from the README's install / quick start sections. Older weeks may lack it. */
  quickstart?: { label: string; code: string }[];
  /** Trending lists it appeared on: "all" or a language slug like "python". */
  lists?: string[];
  /** Source extras. Show HN items carry hn_id / hn_points / hn_comments. */
  meta?: { hn_id?: string; hn_points?: number; hn_comments?: number; hn_title?: string };
};

export type Week = {
  week: string;
  since: string;
  sources: string[];
  generated_at: string;
  summary: {
    categories: Record<string, number>;
    languages: Record<string, number>;
    techs: [string, number][];
    total_new_stars: number;
    /** Rule-written "what happened this week" sentences (older weeks may lack it). */
    narrative?: Bi<string[]>;
  };
  repos: Repo[];
};

export type WeekIndex = {
  latest: string;
  weeks: { week: string; generated_at: string; count: number; top: string[] }[];
};
