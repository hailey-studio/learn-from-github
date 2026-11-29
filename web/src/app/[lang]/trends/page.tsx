import type { Metadata } from "next";
import Link from "next/link";
import { SectionTitle } from "@/components/ui";
import { getAllWeeks } from "@/lib/data";
import { CATEGORY, fmt, isLang, t } from "@/lib/i18n";
import { langAlternates } from "@/lib/site";
import { computeTrends, type Share } from "@/lib/trends";
import type { Lang } from "@/lib/types";

type P = { params: Promise<{ lang: string }> };

export async function generateMetadata({ params }: P): Promise<Metadata> {
  const { lang: l } = await params;
  const lang: Lang = isLang(l) ? l : "zh";
  const d = t(lang);
  return { title: d.trends, description: d.trendsIntro, alternates: langAlternates("/trends", lang) };
}

/** "+3.2" / "−1.0" / "=" in percentage points, text-colored (never status colors). */
function Delta({ v, label }: { v: number | null; label: string }) {
  if (v === null) return null;
  const txt = v === 0 ? "=" : `${v > 0 ? "▲ +" : "▼ −"}${Math.abs(v).toFixed(1)}`;
  return (
    <span className={`font-mono text-xs ${v === 0 ? "text-faint" : "text-muted"}`} title={label}>
      {txt}
    </span>
  );
}

/** Single-hue horizontal bars (magnitude); identity is the text label, not the color. */
function ShareBars({ rows, label, lang }: { rows: Share[]; label: (k: string) => string; lang: Lang }) {
  const d = t(lang);
  const max = Math.max(...rows.map((r) => r.share), 0.0001);
  return (
    <table className="w-full text-sm">
      <thead className="sr-only">
        <tr>
          <th>{d.trendsName}</th>
          <th>{d.trendsShare}</th>
          <th>{d.projects}</th>
          <th>{d.vsLastWeek}</th>
        </tr>
      </thead>
      <tbody>
        {rows.map((r) => (
          <tr key={r.key} className="group" title={`${label(r.key)} · ${r.count} · ${(r.share * 100).toFixed(1)}% · ${d.newStars} ${fmt(r.newStars)}`}>
            <td className="w-[9rem] max-w-[9rem] truncate py-1.5 pr-3 text-muted group-hover:text-ink sm:w-[11rem]">{label(r.key)}</td>
            <td className="py-1.5">
              <span className="block h-2 overflow-hidden rounded-full bg-surface-2">
                <span
                  className="block h-full rounded-full bg-accent/80 transition-colors group-hover:bg-accent"
                  style={{ width: `${(r.share / max) * 100}%` }}
                />
              </span>
            </td>
            <td className="w-14 py-1.5 pl-3 text-right font-mono text-xs text-ink/80">{Math.round(r.share * 100)}%</td>
            <td className="w-16 py-1.5 pl-2 text-right">
              <Delta v={r.delta} label={d.vsLastWeek} />
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export default async function TrendsPage({ params }: P) {
  const { lang: l } = await params;
  const lang: Lang = isLang(l) ? l : "zh";
  const d = t(lang);
  const tr = computeTrends(getAllWeeks());
  const catLabel = (k: string) => CATEGORY[k]?.[lang] ?? k;
  const heatMax = Math.max(1, ...tr.heatmap.flatMap((h) => h.counts));
  const diffMax = Math.max(1, ...tr.difficulty);
  const total = tr.latest.repos.length;
  const shortWeek = (w: string) => w.replace(/^\d{4}-/, "");

  return (
    <div className="space-y-8">
      <header className="relative">
        <div className="glow pointer-events-none absolute -inset-x-10 -top-24 h-64" />
        <div className="relative">
          <p className="font-mono text-xs uppercase tracking-[0.2em] text-accent">{d.trends}</p>
          <h1 className="mt-3 text-3xl font-semibold tracking-tight sm:text-4xl">{d.trendsTitle}</h1>
          <p className="mt-3 max-w-2xl text-muted">{d.trendsIntro}</p>
          {!tr.prev && <p className="mt-4 inline-block rounded-lg border border-line px-3 py-2 text-sm text-muted">{d.oneWeekNote}</p>}
        </div>
      </header>

      <section className="grid gap-4 sm:grid-cols-3">
        <div className="card px-5 py-4">
          <p className="text-xs text-faint">{d.weeksTracked}</p>
          <p className="mt-1 text-2xl font-semibold">{tr.weeks.length}</p>
        </div>
        <div className="card px-5 py-4">
          <p className="text-xs text-faint">{d.beginnerShare}</p>
          <p className="mt-1 text-2xl font-semibold">
            {tr.beginnerFriendly}
            <span className="ml-1 text-base font-normal text-faint">/ {total}</span>
          </p>
        </div>
        <div className="card px-5 py-4">
          <p className="text-xs text-faint">{d.returningCount}</p>
          <p className="mt-1 text-2xl font-semibold">{tr.returning.length}</p>
        </div>
      </section>

      <section className="grid gap-4 lg:grid-cols-2">
        <div className="card p-6">
          <SectionTitle note={tr.prev ? d.deltaNote : undefined}>{d.catShare}</SectionTitle>
          <ShareBars rows={tr.categories} label={catLabel} lang={lang} />
        </div>
        <div className="card p-6">
          <SectionTitle note={tr.prev ? d.deltaNote : undefined}>{d.langShare}</SectionTitle>
          <ShareBars rows={tr.languages} label={(k) => k} lang={lang} />
        </div>
      </section>

      <section className="card overflow-x-auto p-6">
        <SectionTitle note={d.heatNote}>{d.heatTitle}</SectionTitle>
        <table className="w-full border-separate border-spacing-[3px] text-sm">
          <thead>
            <tr>
              <th className="text-left font-normal text-faint" />
              {tr.weeks.map((w) => (
                <th key={w} className="min-w-12 px-1 text-center font-mono text-xs font-normal text-faint">
                  <Link href={`/${lang}/week/${w}`} className="hover:text-ink">
                    {shortWeek(w)}
                  </Link>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {tr.heatmap.map((h) => (
              <tr key={h.key}>
                <td className="whitespace-nowrap pr-3 text-muted">{catLabel(h.key)}</td>
                {h.counts.map((n, i) => (
                  <td
                    key={i}
                    title={`${catLabel(h.key)} · ${tr.weeks[i]} · ${n}`}
                    className="h-8 rounded-md text-center font-mono text-xs"
                    style={{
                      background: n ? `color-mix(in oklab, var(--color-accent) ${15 + (n / heatMax) * 70}%, var(--color-surface-2))` : "var(--color-surface-2)",
                      color: n / heatMax > 0.55 ? "var(--color-bg)" : "var(--color-muted)",
                    }}
                  >
                    {n || ""}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section className="grid gap-4 lg:grid-cols-5">
        <div className="card p-6 lg:col-span-3">
          <SectionTitle note={tr.prev ? d.techNewNote : d.techNote}>{d.techUse}</SectionTitle>
          <div className="flex flex-wrap gap-2">
            {tr.techs.map((x) => (
              <span key={x.name} className="rounded-lg bg-surface-2 px-2.5 py-1 text-sm ring-1 ring-line">
                {x.name} <span className="ml-0.5 font-mono text-xs text-faint">×{x.count}</span>
                {x.isNew && <span className="ml-1.5 rounded bg-accent-2/15 px-1 text-[10px] font-semibold uppercase text-accent-2">{d.newBadge}</span>}
              </span>
            ))}
          </div>
        </div>
        <div className="card p-6 lg:col-span-2">
          <SectionTitle note={d.diffNote}>{d.diffDist}</SectionTitle>
          <div className="flex h-36 items-end gap-2" role="img" aria-label={tr.difficulty.map((n, i) => `${i + 1}: ${n}`).join(", ")}>
            {tr.difficulty.map((n, i) => (
              <div key={i} className="group flex h-full flex-1 flex-col items-center justify-end gap-1" title={`${d.difficulty} ${i + 1} · ${n}`}>
                <span className="font-mono text-xs text-muted">{n || ""}</span>
                <span
                  className="w-full rounded-t-[4px] bg-accent/80 transition-colors group-hover:bg-accent"
                  style={{ height: `${(n / diffMax) * 100}%`, minHeight: n ? 4 : 0 }}
                />
              </div>
            ))}
          </div>
          <div className="mt-2 flex gap-2 border-t border-line pt-2">
            {[1, 2, 3, 4, 5].map((i) => (
              <span key={i} className="flex-1 text-center font-mono text-xs text-faint">
                {i}
              </span>
            ))}
          </div>
        </div>
      </section>

      <section className="card p-6">
        <SectionTitle note={d.returningNote}>{d.returningTitle}</SectionTitle>
        {tr.returning.length ? (
          <ul className="divide-y divide-line">
            {tr.returning.map((r) => (
              <li key={r.id} className="flex flex-wrap items-center justify-between gap-2 py-2.5">
                <Link href={`/${lang}/repo/${r.owner}/${r.name}`} className="hover:text-accent">
                  <span className="text-muted">{r.owner} / </span>
                  {r.name}
                </Link>
                <span className="font-mono text-xs text-faint">{r.weeks.map(shortWeek).join(" · ")}</span>
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-sm text-muted">{d.returningEmpty}</p>
        )}
      </section>
    </div>
  );
}
