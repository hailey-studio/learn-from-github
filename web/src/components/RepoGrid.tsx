"use client";

import Link from "next/link";
import { useEffect, useMemo, useRef, useState } from "react";
import { CATEGORY, fmt } from "@/lib/i18n";
import type { Lang, Repo } from "@/lib/types";
import { CategoryTag, Difficulty, Star } from "./ui";

type Labels = {
  all: string;
  difficulty: string;
  soloTime: string;
  thisPeriod: string;
  viewGuide: string;
  search: string;
  noResults: string;
  clear: string;
  sortBy: string;
  sorts: { rank: string; stars: string; easy: string };
  showHn: string;
  hnPoints: string; // template with {n}
};

type Sort = "rank" | "stars" | "easy";

const HN = "__hn"; // pseudo-category for the Show HN chip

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

export default function RepoGrid({ repos, lang, labels }: { repos: Repo[]; lang: Lang; labels: Labels }) {
  const [cat, setCat] = useState<string | null>(null);
  const cats = useMemo(() => {
    const m = new Map<string, number>();
    repos.forEach((r) => m.set(r.guide.category, (m.get(r.guide.category) ?? 0) + 1));
    return [...m.entries()].sort((a, b) => b[1] - a[1]);
  }, [repos]);
  const hnCount = useMemo(() => repos.filter((r) => r.lists?.includes("hn")).length, [repos]);
  const [q, setQ] = useState("");
  const [sort, setSort] = useState<Sort>("rank");
  const input = useRef<HTMLInputElement>(null);
  const hays = useMemo(() => new Map(repos.map((r) => [r.id, haystack(r)])), [repos]);

  // "/" focuses the search box, like GitHub.
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const el = e.target as HTMLElement;
      if (e.key === "/" && !/^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName) && !el.isContentEditable) {
        e.preventDefault();
        input.current?.focus();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const shown = useMemo(() => {
    const inCat = (r: Repo) => !cat || (cat === HN ? !!r.lists?.includes("hn") : r.guide.category === cat);
    const list = repos.filter((r) => inCat(r) && matches(hays.get(r.id)!, q));
    if (sort === "stars") list.sort((a, b) => b.stars_period - a.stars_period);
    else if (sort === "easy") list.sort((a, b) => a.guide.difficulty - b.guide.difficulty || a.rank - b.rank);
    else list.sort((a, b) => a.rank - b.rank);
    return list;
  }, [repos, hays, cat, q, sort]);

  const chip = (active: boolean) =>
    `rounded-full border px-3 py-1 text-sm transition-colors ${
      active ? "border-accent bg-accent/15 text-ink" : "border-line text-muted hover:border-[#33405e] hover:text-ink"
    }`;

  return (
    <div>
      <div className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-center">
        <label className="relative flex-1">
          <span className="sr-only">{labels.search}</span>
          <svg aria-hidden viewBox="0 0 20 20" className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-faint" fill="none" stroke="currentColor" strokeWidth="2">
            <circle cx="9" cy="9" r="6" />
            <path d="m14 14 4 4" strokeLinecap="round" />
          </svg>
          <input
            ref={input}
            type="search"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            onKeyDown={(e) => e.key === "Escape" && setQ("")}
            placeholder={labels.search}
            className="w-full rounded-xl border border-line bg-surface py-2.5 pl-9 pr-10 text-sm text-ink placeholder:text-faint focus:border-accent focus:outline-none"
          />
          <kbd className="pointer-events-none absolute right-3 top-1/2 hidden -translate-y-1/2 rounded border border-line px-1.5 font-mono text-[11px] text-faint sm:block">
            /
          </kbd>
        </label>
        <label className="flex items-center gap-2 text-sm text-muted">
          <span className="shrink-0">{labels.sortBy}</span>
          <select
            value={sort}
            onChange={(e) => setSort(e.target.value as Sort)}
            className="rounded-xl border border-line bg-surface px-3 py-2.5 text-sm text-ink focus:border-accent focus:outline-none"
          >
            <option value="rank">{labels.sorts.rank}</option>
            <option value="stars">{labels.sorts.stars}</option>
            <option value="easy">{labels.sorts.easy}</option>
          </select>
        </label>
      </div>

      <div className="mb-5 flex flex-wrap gap-2" role="toolbar">
        <button className={chip(cat === null)} onClick={() => setCat(null)} aria-pressed={cat === null}>
          {labels.all} <span className="text-faint">{repos.length}</span>
        </button>
        {cats.map(([k, n]) => (
          <button key={k} className={chip(cat === k)} onClick={() => setCat(cat === k ? null : k)} aria-pressed={cat === k}>
            {CATEGORY[k]?.[lang] ?? k} <span className="text-faint">{n}</span>
          </button>
        ))}
        {hnCount > 0 && (
          <button className={chip(cat === HN)} onClick={() => setCat(cat === HN ? null : HN)} aria-pressed={cat === HN}>
            <span className="text-[#ff6600]">▲</span> {labels.showHn} <span className="text-faint">{hnCount}</span>
          </button>
        )}
      </div>

      {shown.length === 0 && (
        <div className="card flex flex-col items-center gap-3 p-10 text-center text-sm text-muted">
          <p>{labels.noResults}</p>
          <button
            className="rounded-lg border border-line px-3 py-1.5 text-ink hover:border-accent"
            onClick={() => {
              setQ("");
              setCat(null);
            }}
          >
            {labels.clear}
          </button>
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {shown.map((r) => (
          <Link
            key={r.id}
            href={`/${lang}/repo/${r.owner}/${r.name}`}
            className="card card-hover group flex flex-col p-5"
          >
            <div className="mb-3 flex items-start justify-between gap-3">
              <CategoryTag k={r.guide.category} lang={lang} />
              <span className="font-mono text-xs text-faint">#{r.rank}</span>
            </div>
            <h3 className="font-semibold leading-snug">
              <span className="text-muted">{r.owner} / </span>
              <span className="text-ink">{r.name}</span>
            </h3>
            <p className="mt-2 line-clamp-3 text-sm leading-relaxed text-muted">{r.description}</p>

            <div className="mt-4 flex flex-wrap gap-1.5">
              {r.stack.slice(0, 4).map((s) => (
                <span key={s.name} className="rounded-md bg-surface-2 px-2 py-0.5 text-xs text-muted ring-1 ring-line">
                  {s.name}
                </span>
              ))}
              {r.stack.length > 4 && <span className="px-1 text-xs text-faint">+{r.stack.length - 4}</span>}
            </div>

            <div className="mt-auto pt-5">
              <div className="flex items-center justify-between text-xs text-muted">
                <span className="inline-flex items-center gap-1">
                  <Star /> {fmt(r.stars)}
                  {r.stars_period > 0 && (
                    <span className="ml-1 text-accent-2">
                      {labels.thisPeriod}
                      {fmt(r.stars_period)}
                    </span>
                  )}
                  {!!r.meta?.hn_points && (
                    <span className="ml-1 text-[#ff8a3d]">▲ {labels.hnPoints.replace("{n}", String(r.meta.hn_points))}</span>
                  )}
                </span>
                <Difficulty value={r.guide.difficulty} label={labels.difficulty} />
              </div>
              <div className="mt-3 flex items-center justify-between border-t border-line pt-3 text-xs">
                <span className="text-faint">
                  {labels.soloTime} · {r.guide.hours[lang].split(/[（(]/)[0].trim()}
                </span>
                <span className="text-accent opacity-80 transition-opacity group-hover:opacity-100">{labels.viewGuide} →</span>
              </div>
            </div>
          </Link>
        ))}
      </div>
    </div>
  );
}
