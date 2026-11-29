import { CATEGORY } from "@/lib/i18n";
import type { Lang } from "@/lib/types";

export function Difficulty({ value, label }: { value: number; label?: string }) {
  return (
    <span className="inline-flex items-center gap-1.5" title={label ? `${label} ${value}/5` : `${value}/5`}>
      {label && <span className="text-faint">{label}</span>}
      <span className="inline-flex gap-[3px]" aria-label={`${value}/5`}>
        {[1, 2, 3, 4, 5].map((i) => (
          <span key={i} className={`h-1.5 w-3 rounded-full ${i <= value ? "bg-accent" : "bg-line"}`} />
        ))}
      </span>
    </span>
  );
}

export function CategoryTag({ k, lang }: { k: string; lang: Lang }) {
  const c = CATEGORY[k] ?? { zh: k, en: k, color: "#8a92a6" };
  return (
    <span
      className="inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium"
      style={{ color: c.color, background: `${c.color}1a`, border: `1px solid ${c.color}33` }}
    >
      <span className="h-1.5 w-1.5 rounded-full" style={{ background: c.color }} />
      {c[lang]}
    </span>
  );
}

export function SectionTitle({ children, note }: { children: React.ReactNode; note?: string }) {
  return (
    <div className="mb-4">
      <h2 className="text-lg font-semibold tracking-tight">{children}</h2>
      {note && <p className="mt-1 text-sm text-faint">{note}</p>}
    </div>
  );
}

export function Star() {
  return (
    <svg viewBox="0 0 16 16" width="13" height="13" fill="currentColor" aria-hidden>
      <path d="M8 .25a.75.75 0 0 1 .673.418l1.882 3.815 4.21.612a.75.75 0 0 1 .416 1.279l-3.046 2.97.719 4.192a.751.751 0 0 1-1.088.791L8 12.347l-3.766 1.98a.75.75 0 0 1-1.088-.79l.72-4.194L.818 6.374a.75.75 0 0 1 .416-1.28l4.21-.611L7.327.668A.75.75 0 0 1 8 .25Z" />
    </svg>
  );
}
