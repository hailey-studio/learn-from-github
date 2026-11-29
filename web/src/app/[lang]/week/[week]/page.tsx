import { notFound } from "next/navigation";
import WeekView from "@/components/WeekView";
import { getIndex, getWeek } from "@/lib/data";
import { LANGS } from "@/lib/i18n";
import type { Lang } from "@/lib/types";

export const dynamicParams = false;
export const generateStaticParams = () =>
  LANGS.flatMap((lang) => getIndex().weeks.map((w) => ({ lang, week: w.week })));

export default async function WeekPage({ params }: { params: Promise<{ lang: string; week: string }> }) {
  const { lang, week } = await params;
  const w = getWeek(week);
  if (!w) notFound();
  return <WeekView week={w} lang={lang as Lang} />;
}
