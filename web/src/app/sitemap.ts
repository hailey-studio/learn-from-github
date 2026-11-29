import type { MetadataRoute } from "next";
import { allRepoParams, getIndex } from "@/lib/data";
import { LANGS } from "@/lib/i18n";
import { abs } from "@/lib/site";

export const dynamic = "force-static";

export default function sitemap(): MetadataRoute.Sitemap {
  const idx = getIndex();
  const latest = new Date(idx.weeks.find((w) => w.week === idx.latest)?.generated_at ?? Date.now());
  const entry = (path: string, lastModified: Date, priority: number): MetadataRoute.Sitemap[number] => ({
    url: abs(`/zh${path}`),
    lastModified,
    priority,
    alternates: { languages: Object.fromEntries(LANGS.map((l) => [l === "zh" ? "zh-CN" : l, abs(`/${l}${path}`)])) },
  });
  return [
    entry("", latest, 1),
    entry("/archive", latest, 0.5),
    entry("/trends", latest, 0.6),
    ...idx.weeks.map((w) => entry(`/week/${w.week}`, new Date(w.generated_at), 0.6)),
    ...allRepoParams().map((p) => entry(`/repo/${p.owner}/${p.name}`, latest, 0.8)),
  ];
}
