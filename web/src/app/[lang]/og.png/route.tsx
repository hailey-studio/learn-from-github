// Social preview image for the home / week / trends pages. A route named og.png (not the opengraph-image
// file convention) so the static GitHub Pages build writes a real .png file with the right content type.
import { getLatestWeek } from "@/lib/data";
import { LANGS } from "@/lib/i18n";
import { ogCard } from "@/lib/og";

export const dynamic = "force-static";
export const generateStaticParams = () => LANGS.map((lang) => ({ lang }));

export async function GET() {
  const w = getLatestWeek();
  const top = w.repos.slice(0, 3).map((r) => r.name).join(" · ");
  return ogCard({
    kicker: w.week,
    title: "What GitHub is building this week",
    subtitle: `${w.repos.length} trending projects, each with a learning guide and a solo build plan. Top: ${top}`,
  });
}
