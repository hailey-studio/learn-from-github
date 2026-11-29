import { CATEGORY, fmt, t } from "@/lib/i18n";
import type { Lang, Week } from "@/lib/types";
import RepoGrid from "./RepoGrid";
import SubscribeForm from "./SubscribeForm";
import { SectionTitle } from "./ui";

export default function WeekView({ week, lang }: { week: Week; lang: Lang }) {
  const d = t(lang);
  const s = week.summary;
  const cats = Object.entries(s.categories);
  const max = Math.max(...cats.map(([, n]) => n), 1);
  const topCat = cats[0]?.[0];
  const topLang = Object.keys(s.languages)[0] ?? "—";
  const date = new Date(week.generated_at).toLocaleDateString(lang === "zh" ? "zh-CN" : "en-US", {
    month: "short",
    day: "numeric",
  });

  const stats = [
    { v: String(week.repos.length), l: d.projects },
    { v: fmt(s.total_new_stars), l: d.newStars },
    { v: topCat ? CATEGORY[topCat]?.[lang] ?? topCat : "—", l: d.hottestType },
    { v: topLang, l: d.topLang },
  ];

  return (
    <div className="space-y-12">
      <section className="relative">
        <div className="glow pointer-events-none absolute -inset-x-10 -top-24 h-72" />
        <div className="relative">
          <p className="font-mono text-xs uppercase tracking-[0.2em] text-accent">
            GitHub Trending · {week.since} · {date}
          </p>
          <h1 className="mt-3 text-3xl font-semibold tracking-tight sm:text-4xl">{d.weekTitle(week.week)}</h1>
          <p className="mt-3 max-w-2xl text-muted">{d.tagline}</p>
          {!!s.narrative?.[lang]?.length && (
            <div className="mt-6 max-w-3xl rounded-2xl border border-line bg-surface/60 p-5">
              <p className="mb-2 text-xs font-medium uppercase tracking-wider text-accent">{d.weekSummary}</p>
              <p className="text-[15px] leading-relaxed text-ink/90">{s.narrative[lang].join(lang === "zh" ? "" : " ")}</p>
            </div>
          )}

          <dl className="mt-8 grid grid-cols-2 gap-3 sm:grid-cols-4">
            {stats.map((x) => (
              <div key={x.l} className="card px-4 py-3.5">
                <dt className="text-xs text-faint">{x.l}</dt>
                <dd className="mt-1 truncate text-xl font-semibold">{x.v}</dd>
              </div>
            ))}
          </dl>
        </div>
      </section>

      <section className="grid gap-4 lg:grid-cols-5">
        <div className="card p-6 lg:col-span-3">
          <SectionTitle>{d.trendTitle}</SectionTitle>
          <ul className="space-y-3">
            {cats.map(([k, n]) => {
              const c = CATEGORY[k] ?? { zh: k, en: k, color: "#8a92a6" };
              return (
                <li key={k} className="grid grid-cols-[9rem_1fr_2rem] items-center gap-3 text-sm sm:grid-cols-[11rem_1fr_2rem]">
                  <span className="truncate text-muted">{c[lang]}</span>
                  <span className="h-2 overflow-hidden rounded-full bg-surface-2">
                    <span className="block h-full rounded-full" style={{ width: `${(n / max) * 100}%`, background: c.color }} />
                  </span>
                  <span className="text-right font-mono text-xs text-faint">{n}</span>
                </li>
              );
            })}
          </ul>
        </div>
        <div className="card p-6 lg:col-span-2">
          <SectionTitle>{d.techTitle}</SectionTitle>
          <div className="flex flex-wrap gap-2">
            {s.techs.map(([name, n]) => (
              <span key={name} className="rounded-lg bg-surface-2 px-2.5 py-1 text-sm ring-1 ring-line">
                {name} <span className="ml-0.5 font-mono text-xs text-faint">×{n}</span>
              </span>
            ))}
          </div>
        </div>
      </section>

      <section>
        <RepoGrid
          repos={week.repos}
          lang={lang}
          labels={{
            all: d.all,
            difficulty: d.difficulty,
            soloTime: d.soloTime,
            thisPeriod: d.thisPeriod,
            viewGuide: d.viewGuide,
            search: d.search,
            noResults: d.noResults,
            clear: d.clear,
            sortBy: d.sortBy,
            sorts: d.sorts,
            showHn: d.showHn,
            beginner: d.beginner,
            hnPoints: d.hnPoints,
          }}
        />
      </section>

      <SubscribeForm
        lang={lang}
        labels={{
          subscribeTitle: d.subscribeTitle,
          subscribeBody: d.subscribeBody,
          emailPlaceholder: d.emailPlaceholder,
          subscribe: d.subscribe,
          subscribed: d.subscribed,
          subscribeError: d.subscribeError,
          subscribeOff: d.subscribeOff,
        }}
      />
    </div>
  );
}
