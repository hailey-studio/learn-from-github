"use client";

import { useState } from "react";
import type { Lang } from "@/lib/types";

type Labels = {
  subscribeTitle: string;
  subscribeBody: string;
  emailPlaceholder: string;
  subscribe: string;
  subscribed: string;
  subscribeError: string;
  subscribeOff: string;
};

export default function SubscribeForm({ lang, labels }: { lang: Lang; labels: Labels }) {
  const [email, setEmail] = useState("");
  const [state, setState] = useState<"idle" | "busy" | "ok" | "err" | "off">("idle");

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    // The GitHub Pages build is static files only — there is no /api/subscribe to call.
    if (process.env.NEXT_PUBLIC_STATIC_EXPORT === "1") {
      setState("off");
      return;
    }
    setState("busy");
    try {
      const res = await fetch("/api/subscribe", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, lang }),
      });
      setState(res.ok ? "ok" : res.status === 503 ? "off" : "err");
    } catch {
      setState("err");
    }
  }

  const msg = { ok: labels.subscribed, err: labels.subscribeError, off: labels.subscribeOff }[state as "ok"];

  return (
    <div className="card relative overflow-hidden p-6 sm:p-8">
      <div className="glow pointer-events-none absolute inset-0 opacity-70" />
      <div className="relative flex flex-col gap-5 md:flex-row md:items-center md:justify-between">
        <div>
          <h2 className="text-xl font-semibold tracking-tight">✉️ {labels.subscribeTitle}</h2>
          <p className="mt-1.5 text-sm text-muted">{labels.subscribeBody}</p>
        </div>
        {state === "ok" ? (
          <p className="text-sm text-accent-2" role="status">{msg}</p>
        ) : (
          <form onSubmit={submit} className="flex w-full max-w-md flex-col gap-2 sm:flex-row">
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder={labels.emailPlaceholder}
              aria-label={labels.emailPlaceholder}
              className="min-w-0 flex-1 rounded-xl border border-line bg-bg px-4 py-2.5 text-sm placeholder:text-faint focus:border-accent focus:outline-none"
            />
            <button
              disabled={state === "busy"}
              className="rounded-xl bg-accent px-5 py-2.5 text-sm font-medium text-[#0a0c11] transition-opacity hover:opacity-90 disabled:opacity-50"
            >
              {state === "busy" ? "…" : labels.subscribe}
            </button>
          </form>
        )}
      </div>
      {msg && state !== "ok" && <p className="relative mt-3 text-sm text-[#f87171]" role="alert">{msg}</p>}
    </div>
  );
}
