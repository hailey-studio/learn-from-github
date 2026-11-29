import type { Metadata } from "next";
import Link from "next/link";
import { getIndex } from "@/lib/data";
import { isLang, t } from "@/lib/i18n";
import { langAlternates } from "@/lib/site";
import type { Lang } from "@/lib/types";

export async function generateMetadata({ params }: { params: Promise<{ lang: string }> }): Promise<Metadata> {
  const { lang: l } = await params;
  const lang: Lang = isLang(l) ? l : "zh";
  return { title: t(lang).archiveTitle, alternates: langAlternates("/archive", lang) };
}

export default async function Archive({ params }: { params: Promise<{ lang: string }> }) {
  const { lang } = (await params) as { lang: Lang };
  const d = t(lang);
  const idx = getIndex();
  return (
    <div>
      <h1 className="text-3xl font-semibold tracking-tight">{d.archiveTitle}</h1>
      <ul className="mt-8 space-y-3">
        {idx.weeks.map((w) => (
          <li key={w.week}>
            <Link href={`/${lang}/week/${w.week}`} className="card card-hover flex flex-col gap-1 p-5 sm:flex-row sm:items-center sm:justify-between">
              <span className="font-semibold">{d.weekTitle(w.week)}</span>
              <span className="text-sm text-muted">
                {d.weekOf} {w.top.join(" · ")}
              </span>
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}
