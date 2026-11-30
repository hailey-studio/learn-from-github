// Social preview image for one repo's guide (see ../../../../og.png/route.tsx for why this is a route).
import { allRepoParams, findRepo } from "@/lib/data";
import { LANGS } from "@/lib/i18n";
import { ogCard } from "@/lib/og";

export const dynamic = "force-static";
export const generateStaticParams = () => LANGS.flatMap((lang) => allRepoParams().map((p) => ({ lang, ...p })));

export async function GET(_: Request, { params }: { params: Promise<{ owner: string; name: string }> }) {
  const { owner, name } = await params;
  const hit = findRepo(owner, name);
  if (!hit) return ogCard({ kicker: "", title: `${owner}/${name}` });
  const { repo: r, week } = hit;
  return ogCard({
    kicker: week.week,
    title: r.id,
    subtitle: r.guide.one_liner.en || r.description,
    category: r.guide.category,
    difficulty: r.guide.difficulty,
    footer: r.stack.length ? `${r.stack.length} technologies · solo build plan` : "Solo build plan inside",
  });
}
