import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import CopyButton from "@/components/CopyButton";
import { CategoryTag, Difficulty, SectionTitle, Star } from "@/components/ui";
import { allRepoParams, findRepo, getAllWeeks } from "@/lib/data";
import { easierAlternatives, neighbors, relatedRepos } from "@/lib/related";
import { KIND, LANGS, fmt, isLang, t } from "@/lib/i18n";
import { langAlternates } from "@/lib/site";
import type { Lang, Tech } from "@/lib/types";

type P = { params: Promise<{ lang: string; owner: string; name: string }> };

export const dynamicParams = false;
export const generateStaticParams = () => LANGS.flatMap((lang) => allRepoParams().map((p) => ({ lang, ...p })));

export async function generateMetadata({ params }: P): Promise<Metadata> {
  const { lang: l, owner, name } = await params;
  const lang: Lang = isLang(l) ? l : "zh";
  const hit = findRepo(owner, name);
  if (!hit) return {};
  const r = hit.repo;
  const title = `${r.id} · ${t(lang).guideFor}`;
  const description = r.guide.one_liner[lang];
  const path = `/repo/${r.owner}/${r.name}`;
  return {
    title,
    description,
    alternates: langAlternates(path, lang),
    openGraph: {
      type: "article",
      title,
      description,
      url: `/${lang}${path}`,
      images: [{ url: `/${lang}${path}/og.png`, width: 1200, height: 630 }],
    },
    twitter: { card: "summary_large_image", title, description, images: [`/${lang}${path}/og.png`] },
  };
}

function Bullets({ items, marker = "•" }: { items: string[]; marker?: string }) {
  return (
    <ul className="space-y-2.5">
      {items.map((x, i) => (
        <li key={i} className="flex gap-3 text-[15px] leading-relaxed text-ink/90">
          <span className="mt-0.5 shrink-0 text-accent">{marker}</span>
          <span>{x}</span>
        </li>
      ))}
    </ul>
  );
}

export default async function RepoPage({ params }: P) {
  const { lang: l, owner, name } = await params;
  const lang = l as Lang;
  const hit = findRepo(owner, name);
  if (!hit) notFound();
  const { repo: r, week } = hit;
  const g = r.guide;
  const d = t(lang);

  const allWeeks = getAllWeeks();
  const easier = g.difficulty >= 3 ? easierAlternatives(r, allWeeks) : [];
  const easierIds = new Set(easier.map((x) => x.repo.id));
  const related = relatedRepos(r, allWeeks, 6)
    .filter((x) => !easierIds.has(x.repo.id))
    .slice(0, 3);
  const { prev, next } = neighbors(r, week);

  const byKind = new Map<string, Tech[]>();
  r.stack.forEach((s) => byKind.set(s.kind, [...(byKind.get(s.kind) ?? []), s]));

  return (
    <article className="space-y-8">
      <Link href={`/${lang}/week/${week.week}`} className="text-sm text-muted hover:text-ink">
        {d.back}
      </Link>

      <header className="relative">
        <div className="glow pointer-events-none absolute -inset-x-10 -top-20 h-64" />
        <div className="relative">
          <div className="flex flex-wrap items-center gap-3">
            <CategoryTag k={g.category} lang={lang} />
            <span className="font-mono text-xs text-faint">
              #{r.rank} · {d.weekTitle(week.week)}
            </span>
            {r.lists?.map((l) => (
              <span key={l} className="rounded-full border border-line px-2 py-0.5 text-xs text-muted">
                {d.onList(l)}
              </span>
            ))}
          </div>
          <h1 className="mt-4 text-3xl font-semibold tracking-tight sm:text-4xl">
            <span className="text-muted">{r.owner} / </span>
            {r.name}
          </h1>
          <p className="mt-3 max-w-3xl text-lg leading-relaxed text-muted">{r.description}</p>
          <div className="mt-6 flex flex-wrap items-center gap-x-6 gap-y-3 text-sm">
            <span className="inline-flex items-center gap-1.5 text-muted">
              <Star /> {fmt(r.stars)} {d.stars}
              {r.stars_period > 0 && <span className="text-accent-2">({d.thisPeriod}{fmt(r.stars_period)})</span>}
            </span>
            {r.language && <span className="text-muted">{r.language}</span>}
            <Difficulty value={g.difficulty} label={d.difficulty} />
            <span className="text-muted">
              <span className="text-faint">{d.soloTime}</span> {g.hours[lang]}
            </span>
            <span className="ml-auto flex flex-wrap gap-2">
              {r.meta?.hn_id && (
                <a
                  href={`https://news.ycombinator.com/item?id=${r.meta.hn_id}`}
                  target="_blank"
                  rel="noreferrer"
                  className="rounded-xl border border-line px-4 py-2 text-sm hover:border-[#ff6600]"
                >
                  <span className="text-[#ff6600]">▲</span> {d.hnDiscuss(r.meta.hn_comments ?? 0)} ↗
                </a>
              )}
              <a href={r.url} target="_blank" rel="noreferrer" className="rounded-xl border border-line px-4 py-2 text-sm hover:border-accent">
                {d.onGithub} ↗
              </a>
            </span>
          </div>
        </div>
      </header>

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          <section className="card p-6">
            <SectionTitle>{d.why}</SectionTitle>
            <p className="text-[15px] leading-relaxed text-ink/90">{g.why_it_matters[lang]}</p>
          </section>

          {!!r.quickstart?.length && (
            <section className="card p-6">
              <SectionTitle note={d.quickstartNote}>{d.quickstart}</SectionTitle>
              <div className="space-y-4">
                {r.quickstart.map((b, i) => (
                  <div key={i}>
                    <div className="mb-1.5 flex items-center justify-between gap-3">
                      <span className="truncate text-xs text-faint">{b.label || d.quickstartStep(i + 1)}</span>
                      <CopyButton text={b.code} label={d.copy} done={d.copied} />
                    </div>
                    <pre className="overflow-x-auto rounded-xl bg-bg p-4 font-mono text-[13px] leading-relaxed text-ink/90 ring-1 ring-line">
                      <code>{b.code}</code>
                    </pre>
                  </div>
                ))}
              </div>
            </section>
          )}

          <section className="card p-6">
            <SectionTitle>{d.how}</SectionTitle>
            <Bullets items={g.how_it_works[lang]} />
          </section>

          <section className="card p-6">
            <SectionTitle>{d.learn}</SectionTitle>
            <Bullets items={g.learn[lang]} marker="→" />
          </section>

          {g.side_project && (
            <section className="card relative overflow-hidden p-6">
              <div className="glow pointer-events-none absolute inset-0 opacity-40" />
              <div className="relative">
                <SectionTitle note={d.sideProjectNote}>{d.sideProject(g.side_project.days)}</SectionTitle>
                <h3 className="text-xl font-semibold tracking-tight text-accent-2">{g.side_project.title}</h3>
                <p className="mt-2 text-[15px] leading-relaxed text-ink/90">{g.side_project.pitch[lang]}</p>
                <ul className="mt-4 grid gap-2 sm:grid-cols-2">
                  {g.side_project.features[lang].map((f, i) => (
                    <li key={i} className="flex gap-2 rounded-lg bg-bg/60 px-3 py-2 text-sm text-ink/90 ring-1 ring-line">
                      <span className="text-accent-2">✓</span>
                      <span>{f}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </section>
          )}

          <section className="card p-6">
            <SectionTitle>{d.plan}</SectionTitle>
            <ol className="relative space-y-6 border-l border-line pl-6">
              {g.build_plan[lang].map((step, i) => (
                <li key={i} className="relative">
                  <span className="absolute -left-[37px] grid h-6 w-6 place-items-center rounded-full border border-accent/50 bg-bg font-mono text-xs text-accent">
                    {i + 1}
                  </span>
                  <h3 className="font-medium">{step.title}</h3>
                  <p className="mt-1 text-sm leading-relaxed text-muted">{step.detail}</p>
                </li>
              ))}
            </ol>
          </section>

          <section className="card p-6">
            <SectionTitle>{d.twist}</SectionTitle>
            <Bullets items={g.twist_ideas[lang]} marker="✦" />
          </section>
        </div>

        <aside className="space-y-6">
          <section className="card p-6">
            <SectionTitle note={d.stackNote}>{d.stack}</SectionTitle>
            <div className="space-y-4">
              {[...byKind.entries()].map(([kind, techs]) => (
                <div key={kind}>
                  <h3 className="mb-2 text-xs uppercase tracking-wider text-faint">{KIND[kind]?.[lang] ?? kind}</h3>
                  <div className="flex flex-wrap gap-1.5">
                    {techs.map((s) => (
                      <span key={s.name} title={s.evidence} className="rounded-md bg-surface-2 px-2 py-1 text-sm ring-1 ring-line">
                        {s.name}
                      </span>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </section>

          <section className="card p-6">
            <SectionTitle>{d.starter}</SectionTitle>
            <div className="flex flex-wrap gap-1.5">
              {g.starter_stack[lang].map((s) => (
                <span key={s} className="rounded-md bg-accent/10 px-2 py-1 text-sm text-accent ring-1 ring-accent/25">
                  {s}
                </span>
              ))}
            </div>
          </section>

          <section className="card p-6">
            <div className="mb-3 flex items-start justify-between gap-3">
              <h2 className="text-lg font-semibold tracking-tight">{d.resume}</h2>
              <CopyButton text={g.resume_line[lang]} label={d.copy} done={d.copied} />
            </div>
            <p className="rounded-xl bg-bg p-4 text-sm leading-relaxed text-ink/90 ring-1 ring-line">{g.resume_line[lang]}</p>
          </section>

          {r.readme_excerpt && (
            <section className="card p-6">
              <SectionTitle>{d.readme}</SectionTitle>
              <p className="text-sm leading-relaxed text-muted">{r.readme_excerpt}</p>
            </section>
          )}

          <p className="px-1 text-xs leading-relaxed text-faint">
            {g.analyzer === "rules" ? d.rulesNote : d.aiNote(g.analyzer.replace(/^(claude|deepseek):/, ""))}
          </p>
        </aside>
      </div>

      {easier.length > 0 && (
        <section>
          <SectionTitle note={d.easierNote}>{d.easier}</SectionTitle>
          <div className="grid gap-3 sm:grid-cols-3">
            {easier.map((x) => (
              <Link
                key={x.repo.id}
                href={`/${lang}/repo/${x.repo.owner}/${x.repo.name}`}
                className="card card-hover flex flex-col gap-2 p-4"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="truncate text-sm font-medium">
                    <span className="text-muted">{x.repo.owner} / </span>
                    {x.repo.name}
                  </span>
                  <Difficulty value={x.repo.guide.difficulty} />
                </div>
                <p className="line-clamp-2 text-xs leading-relaxed text-muted">{x.repo.guide.one_liner[lang]}</p>
                <p className="mt-auto text-xs text-faint">{x.repo.guide.hours[lang].split(/[（(]/)[0].trim()}</p>
              </Link>
            ))}
          </div>
        </section>
      )}

      {related.length > 0 && (
        <section>
          <SectionTitle note={d.relatedNote}>{d.related}</SectionTitle>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {related.map((x) => (
              <Link key={x.repo.id} href={`/${lang}/repo/${x.repo.owner}/${x.repo.name}`} className="card card-hover flex flex-col gap-3 p-5">
                <div className="flex items-start justify-between gap-3">
                  <CategoryTag k={x.repo.guide.category} lang={lang} />
                  <Difficulty value={x.repo.guide.difficulty} />
                </div>
                <h3 className="font-semibold leading-snug">
                  <span className="text-muted">{x.repo.owner} / </span>
                  {x.repo.name}
                </h3>
                <p className="line-clamp-2 text-sm leading-relaxed text-muted">{x.repo.guide.one_liner[lang]}</p>
                <p className="mt-auto text-xs text-faint">
                  {[x.sameCategory && d.relSameCat, x.sharedTech.length > 0 && d.relShared(x.sharedTech.slice(0, 3).join(" · "))]
                    .filter(Boolean)
                    .join(" ｜ ") || d.relSameLang}
                </p>
              </Link>
            ))}
          </div>
        </section>
      )}

      <nav className="grid gap-3 border-t border-line pt-6 sm:grid-cols-2" aria-label={d.weekNav}>
        {prev ? (
          <Link href={`/${lang}/repo/${prev.owner}/${prev.name}`} className="card card-hover p-4">
            <span className="text-xs text-faint">← {d.prevRepo} · #{prev.rank}</span>
            <span className="mt-1 block truncate font-medium">{prev.id}</span>
          </Link>
        ) : (
          <span />
        )}
        {next && (
          <Link href={`/${lang}/repo/${next.owner}/${next.name}`} className="card card-hover p-4 text-right">
            <span className="text-xs text-faint">
              #{next.rank} · {d.nextRepo} →
            </span>
            <span className="mt-1 block truncate font-medium">{next.id}</span>
          </Link>
        )}
      </nav>
    </article>
  );
}
