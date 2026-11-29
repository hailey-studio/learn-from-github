import WeekView from "@/components/WeekView";
import { getLatestWeek } from "@/lib/data";
import type { Lang } from "@/lib/types";

export default async function Home({ params }: { params: Promise<{ lang: string }> }) {
  const { lang } = await params;
  return <WeekView week={getLatestWeek()} lang={lang as Lang} />;
}
