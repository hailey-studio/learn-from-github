/** Shared look for the 1200×630 social preview images (Open Graph / Twitter cards). */
import { ImageResponse } from "next/og";
import { CATEGORY } from "./i18n";

export const OG_SIZE = { width: 1200, height: 630 };

/**
 * next/og's built-in font has no CJK or emoji glyphs. Bilingual descriptions usually put the English after the
 * Chinese ("两小时训出大模型。Train your own LLM…"), so keep what follows the last CJK character; then drop any
 * remaining non-Latin symbols so nothing renders as tofu.
 */
const CJK = /[⺀-鿿가-힯豈-﫿＀-￯　-〿]+/;
export const latinOnly = (s: string) => {
  const parts = s.split(CJK);
  return parts[parts.length - 1]
    // Only glyphs the bundled Latin font really has — anything else makes next/og try to download a fallback
    // font from a CDN at build time, which fails offline.
    .replace(/[^ -ÿ–—‘’“”•…]/g, "")
    .replace(/\s+/g, " ")
    .replace(/^[\s.,;:!?·-]+/, "")
    .trim();
};

const clip = (s: string, n: number) => (s.length > n ? s.slice(0, n - 1).replace(/\s+\S*$/, "") + "…" : s);

export function ogCard(opts: {
  kicker: string;
  title: string;
  subtitle?: string;
  category?: string;
  difficulty?: number;
  footer?: string;
}) {
  const cat = opts.category ? CATEGORY[opts.category] : undefined;
  const subtitle = opts.subtitle ? clip(latinOnly(opts.subtitle), 150) : "";
  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          padding: "64px 72px",
          background: "linear-gradient(135deg, #0a0c11 0%, #11141b 55%, #16203a 100%)",
          color: "#e7e9f0",
          fontFamily: "sans-serif",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 18 }}>
          <div
            style={{
              width: 52,
              height: 52,
              borderRadius: 14,
              background: "linear-gradient(135deg, #7c9cff, #5eead4)",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
            }}
          >
            {/* Drawn, not a "↗" character: the built-in font has no arrows. */}
            <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="#0a0c11" strokeWidth="3" strokeLinecap="round">
              <path d="M7 17L17 7M9 7h8v8" />
            </svg>
          </div>
          <div style={{ fontSize: 30, fontWeight: 600 }}>Learn from GitHub</div>
          <div style={{ marginLeft: "auto", fontSize: 24, color: "#7c9cff", letterSpacing: 2 }}>{opts.kicker}</div>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 22 }}>
          {cat && (
            <div style={{ display: "flex" }}>
              <div
                style={{
                  fontSize: 24,
                  padding: "6px 18px",
                  borderRadius: 999,
                  color: cat.color,
                  border: `2px solid ${cat.color}66`,
                  background: `${cat.color}1f`,
                }}
              >
                {cat.en}
              </div>
            </div>
          )}
          <div style={{ fontSize: opts.title.length > 34 ? 58 : 72, fontWeight: 700, lineHeight: 1.1 }}>{opts.title}</div>
          {subtitle && <div style={{ fontSize: 30, lineHeight: 1.4, color: "#a9b0c2" }}>{subtitle}</div>}
        </div>

        <div style={{ display: "flex", alignItems: "center", fontSize: 24, color: "#8a92a6" }}>
          {typeof opts.difficulty === "number" && (
            <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
              <span style={{ marginRight: 8 }}>Difficulty</span>
              {[1, 2, 3, 4, 5].map((i) => (
                <div
                  key={i}
                  style={{ width: 34, height: 10, borderRadius: 5, background: i <= opts.difficulty! ? "#7c9cff" : "#2a3142" }}
                />
              ))}
            </div>
          )}
          <div style={{ marginLeft: "auto", whiteSpace: "nowrap", overflow: "hidden", maxWidth: 640 }}>
            {opts.footer ?? "Learning guides from GitHub Trending · weekly"}
          </div>
        </div>
      </div>
    ),
    OG_SIZE,
  );
}
