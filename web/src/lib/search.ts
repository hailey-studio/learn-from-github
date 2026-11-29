/** Client-side search over a week's repos (used by RepoGrid). */
import { CATEGORY } from "./i18n";
import type { Repo } from "./types";

/** Lower-cased text a repo can be found by: name, description, language, stack, topics, category in both languages. */
export function haystack(r: Repo): string {
  const cat = CATEGORY[r.guide.category];
  return [
    r.id,
    r.description,
    r.language ?? "",
    ...r.stack.map((s) => s.name),
    ...r.topics,
    cat?.zh ?? "",
    cat?.en ?? "",
    r.guide.one_liner.zh,
    r.guide.one_liner.en,
  ]
    .join(" \n ")
    .toLowerCase();
}

/** Every whitespace-separated term must match somewhere. */
export function matches(hay: string, query: string): boolean {
  const terms = query.toLowerCase().trim().split(/\s+/).filter(Boolean);
  return terms.every((t) => hay.includes(t));
}
