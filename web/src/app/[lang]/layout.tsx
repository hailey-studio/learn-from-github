import type { Metadata } from "next";
// Fonts ship with the `geist` package (next/font/local under the hood), so builds never depend on
// reaching Google Fonts — a flaky connection used to fail the whole build.
import { GeistMono } from "geist/font/mono";
import { GeistSans } from "geist/font/sans";
import Link from "next/link";
import { notFound } from "next/navigation";
import { LANGS, isLang, t } from "@/lib/i18n";
import { SITE_URL, langAlternates } from "@/lib/site";
import "../globals.css";

const sans = GeistSans;
const mono = GeistMono;

export const generateStaticParams = () => LANGS.map((lang) => ({ lang }));
export const dynamicParams = false;

export async function generateMetadata({ params }: { params: Promise<{ lang: string }> }): Promise<Metadata> {
  const { lang } = await params;
  const d = t(isLang(lang) ? lang : "zh");
  const l = isLang(lang) ? lang : "zh";
  return {
    metadataBase: new URL(SITE_URL),
    title: { default: d.brand, template: `%s · ${d.brand}` },
    description: d.tagline,
    alternates: langAlternates("", l),
    openGraph: {
      type: "website",
      siteName: d.brand,
      title: d.brand,
      description: d.tagline,
      locale: l === "zh" ? "zh_CN" : "en_US",
      url: `/${l}`,
      images: [{ url: `/${l}/og.png`, width: 1200, height: 630 }],
    },
    twitter: { card: "summary_large_image", title: d.brand, description: d.tagline, images: [`/${l}/og.png`] },
  };
}

export default async function LangLayout({
  children,
  params,
}: {
  children: React.ReactNode;
  params: Promise<{ lang: string }>;
}) {
  const { lang } = await params;
  if (!isLang(lang)) notFound();
  const d = t(lang);
  const other = lang === "zh" ? "en" : "zh";

  return (
    <html lang={lang === "zh" ? "zh-CN" : "en"}>
      <body className={`${sans.variable} ${mono.variable} min-h-screen`}>
        <header className="sticky top-0 z-20 border-b border-line/70 bg-bg/80 backdrop-blur">
          <div className="mx-auto flex h-14 max-w-6xl items-center justify-between px-4 sm:px-6">
            <Link href={`/${lang}`} className="flex items-center gap-2 font-semibold tracking-tight">
              <span className="grid h-7 w-7 place-items-center rounded-lg bg-gradient-to-br from-accent to-accent-2 text-sm text-bg">
                ↗
              </span>
              {d.brand}
            </Link>
            <nav className="flex items-center gap-1 text-sm">
              <Link href={`/${lang}`} className="rounded-lg px-3 py-1.5 text-muted hover:bg-surface hover:text-ink">
                {d.thisWeek}
              </Link>
              <Link href={`/${lang}/trends`} className="rounded-lg px-3 py-1.5 text-muted hover:bg-surface hover:text-ink">
                {d.trends}
              </Link>
              <Link href={`/${lang}/archive`} className="rounded-lg px-3 py-1.5 text-muted hover:bg-surface hover:text-ink">
                {d.archive}
              </Link>
              <Link
                href={`/${other}`}
                className="ml-1 rounded-lg border border-line px-2.5 py-1 text-xs text-muted hover:border-accent hover:text-ink"
              >
                {d.langSwitch}
              </Link>
            </nav>
          </div>
        </header>
        <main className="mx-auto max-w-6xl px-4 py-10 sm:px-6">{children}</main>
        <footer className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-2 px-4 pb-10 text-xs text-faint sm:px-6">
          <span>{d.footer}</span>
          <a href={`${process.env.NEXT_PUBLIC_BASE_PATH ?? ""}/${lang}/feed.xml`} className="hover:text-ink">
            {d.rss}
          </a>
        </footer>
      </body>
    </html>
  );
}
