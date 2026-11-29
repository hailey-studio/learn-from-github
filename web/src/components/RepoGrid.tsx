"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { CATEGORY, fmt } from "@/lib/i18n";
import type { Lang, Repo } from "@/lib/types";
import { CategoryTag, Difficulty, Star } from "./ui";

type Labels = { all: string; difficulty: string; soloTime: string; thisPeriod: string; viewGuide: string };

export default function RepoGrid({ repos, lang, labels }: { repos: Repo[]; lang: Lang; labels: Labels }) {
  const [cat, setCat] = useState<string | null>(null);
  const cats = useMemo(() => {
    const m = new Map<string, number>();
    repos.forEach((r) => m.set(r.guide.category, (m.get(r.guide.category) ?? 0) + 1));
    return [...m.entries()].sort((a, b) => b[1] - a[1]);
  }, [repos]);
  const shown = cat ? repos.filter((r) => r.guide.category === cat) : repos;

  const chip = (active: boolean) =>
    `rounded-full border px-3 py-1 text-sm transition-colors ${
      active ? "border-accent bg-accent/15 text-ink" : "border-line text-muted hover:border-[#33405e] hover:text-ink"
    }`;

  return (
    <div>
      <div className="mb-5 flex flex-wrap gap-2" role="toolbar">
        <button className={chip(cat === null)} onClick={() => setCat(null)} aria-pressed={cat === null}>
          {labels.all} <span className="text-faint">{repos.length}</span>
        </button>
        {cats.map(([k, n]) => (
          <button key={k} className={chip(cat === k)} onClick={() => setCat(cat === k ? null : k)} aria-pressed={cat === k}>
            {CATEGORY[k]?.[lang] ?? k} <span className="text-faint">{n}</span>
          </button>
        ))}
      </div>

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
