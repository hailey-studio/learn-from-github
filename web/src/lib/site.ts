/** Absolute site origin, used for canonical URLs, sitemap, RSS and Open Graph.
 * Vercel injects VERCEL_PROJECT_PRODUCTION_URL at build time, so no manual setup is needed there. */
export const SITE_URL = (
  process.env.NEXT_PUBLIC_SITE_URL ||
  (process.env.VERCEL_PROJECT_PRODUCTION_URL && `https://${process.env.VERCEL_PROJECT_PRODUCTION_URL}`) ||
  "http://localhost:3000"
).replace(/\/$/, "");

export const abs = (path: string) => `${SITE_URL}${path.startsWith("/") ? path : `/${path}`}`;

/** hreflang alternates for a path that exists in both languages, e.g. "/repo/a/b" → {zh: "/zh/repo/a/b", en: …}. */
export const langAlternates = (path: string, lang: string) => ({
  canonical: `/${lang}${path}`,
  languages: { "zh-CN": `/zh${path}`, en: `/en${path}` },
  types: { "application/rss+xml": `/${lang}/feed.xml` },
});
