import type { NextConfig } from "next";

/**
 * Two ways to ship the same site:
 * - default (Vercel / `next start`): server build, `/` redirects to `/zh`, `/api/subscribe` works.
 * - STATIC_EXPORT=1 (GitHub Pages): plain files in `out/`, served under BASE_PATH (e.g. "/learn-from-github").
 *   No server, so no redirects and no API route — the Pages workflow removes `src/app/api` before building
 *   and writes a tiny `out/index.html` that forwards `/` to `/zh/`.
 */
const isStatic = process.env.STATIC_EXPORT === "1";
const basePath = process.env.BASE_PATH || "";

const nextConfig: NextConfig = isStatic
  ? {
      output: "export",
      basePath,
      trailingSlash: true,
      images: { unoptimized: true },
      env: { NEXT_PUBLIC_BASE_PATH: basePath, NEXT_PUBLIC_STATIC_EXPORT: "1" },
    }
  : {
      async redirects() {
        return [{ source: "/", destination: "/zh", permanent: false }];
      },
    };

export default nextConfig;
