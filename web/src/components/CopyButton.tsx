"use client";

import { useState } from "react";

export default function CopyButton({ text, label, done }: { text: string; label: string; done: string }) {
  const [ok, setOk] = useState(false);
  return (
    <button
      onClick={async () => {
        try {
          await navigator.clipboard.writeText(text);
          setOk(true);
          setTimeout(() => setOk(false), 1500);
        } catch {}
      }}
      className="shrink-0 rounded-lg border border-line px-3 py-1 text-xs text-muted transition-colors hover:border-accent hover:text-ink"
    >
      {ok ? `✓ ${done}` : label}
    </button>
  );
}
