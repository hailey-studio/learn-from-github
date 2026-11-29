import { getIndex, getWeek } from "@/lib/data";
import { LANGS, isLang, t } from "@/lib/i18n";
import { abs } from "@/lib/site";

export const dynamic = "force-static";
export const generateStaticParams = () => LANGS.map((lang) => ({ lang }));

const esc = (s: string) =>
  s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

/** One RSS item per repo guide, newest week first. */
export async function GET(_: Request, { params }: { params: Promise<{ lang: string }> }) {
  const { lang: l } = await params;
  const lang = isLang(l) ? l : "zh";
  const d = t(lang);
  const items: string[] = [];
  for (const w of getIndex().weeks.slice(0, 8)) {
    const week = getWeek(w.week);
    if (!week) continue;
    for (const r of week.repos) {
      const url = abs(`/${lang}/repo/${r.owner}/${r.name}`);
      const body = [r.guide.one_liner[lang], r.guide.why_it_matters[lang]].join("\n\n");
      items.push(`<item>
  <title>${esc(`${r.id} · ${week.week}`)}</title>
  <link>${url}</link>
  <guid isPermaLink="false">${esc(`${week.week}/${r.id}`)}</guid>
  <pubDate>${new Date(week.generated_at).toUTCString()}</pubDate>
  <category>${esc(r.guide.category)}</category>
  <description>${esc(body)}</description>
</item>`);
    }
  }
  const xml = `<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
<channel>
  <title>${esc(d.brand)}</title>
  <link>${abs(`/${lang}`)}</link>
  <atom:link href="${abs(`/${lang}/feed.xml`)}" rel="self" type="application/rss+xml"/>
  <description>${esc(d.tagline)}</description>
  <language>${lang === "zh" ? "zh-CN" : "en"}</language>
${items.join("\n")}
</channel>
</rss>`;
  return new Response(xml, { headers: { "Content-Type": "application/rss+xml; charset=utf-8" } });
}
