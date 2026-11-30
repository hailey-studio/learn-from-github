import type { Metadata } from "next";
import { notFound } from "next/navigation";
import WeekView from "@/components/WeekView";
import { getIndex, getWeek } from "@/lib/data";
import { LANGS, isLang, t } from "@/lib/i18n";
import { langAlternates } from "@/lib/site";
import type { Lang } from "@/lib/types";

export const dynamicParams = false;
export const generateStaticParams = () =>
  LANGS.flatMap((lang) => getIndex().weeks.map((w) => ({ lang, week: w.week })));

export async function generateMetadata({ params }: { params: Promise<{ lang: string; week: string }> }): Promise<Metadata> {
  const { lang: l, week } = await params;
  const lang: Lang = isLang(l) ? l : "zh";
  const w = getWeek(week);
  if (!w) return {};
  const title = t(lang).weekTitle(week);
  const description = w.repos.slice(0, 5).map((r) => r.id).join(" · ");
  return { title, description, alternates: langAlternates(`/week/${week}`, lang), openGraph: { title, description, images: [{ url: `/${lang}/og.png`, width: 1200, height: 630 }] } };
}

export default async function WeekPage({ params }: { params: Promise<{ lang: string; week: string }> }) {
  const { lang, week } = await params;
  const w = getWeek(week);
  if (!w) notFound();
  return <WeekView week={w} lang={lang as Lang} />;
}
