import "server-only";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { cache } from "react";
import type { Repo, Week, WeekIndex } from "./types";

const DATA = join(process.cwd(), "data");

export const getIndex = cache((): WeekIndex => JSON.parse(readFileSync(join(DATA, "index.json"), "utf8")));

export const getWeek = cache((week: string): Week | null => {
  if (!/^\d{4}-W\d{2}$/.test(week)) return null;
  try {
    return JSON.parse(readFileSync(join(DATA, "weeks", `${week}.json`), "utf8"));
  } catch {
    return null;
  }
});

export const getLatestWeek = (): Week => getWeek(getIndex().latest)!;

/** Newest appearance of a repo across all weeks. */
export const findRepo = cache((owner: string, name: string): { repo: Repo; week: Week } | null => {
  const id = `${owner}/${name}`.toLowerCase();
  for (const w of getIndex().weeks) {
    const week = getWeek(w.week);
    const repo = week?.repos.find((r) => r.id.toLowerCase() === id);
    if (week && repo) return { repo, week };
  }
  return null;
});

export const allRepoParams = () => {
  const seen = new Set<string>();
  const out: { owner: string; name: string }[] = [];
  for (const w of getIndex().weeks) {
    for (const r of getWeek(w.week)?.repos ?? []) {
      if (!seen.has(r.id)) {
        seen.add(r.id);
        out.push({ owner: r.owner, name: r.name });
      }
    }
  }
  return out;
};

/** Every week we have, newest first. */
export const getAllWeeks = cache((): Week[] =>
  getIndex()
    .weeks.map((w) => getWeek(w.week))
    .filter((w): w is Week => !!w),
);
