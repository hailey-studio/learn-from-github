import { NextResponse } from "next/server";

const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

/** Add an email to the Resend audience the weekly digest is sent to. */
export async function POST(req: Request) {
  const key = process.env.RESEND_API_KEY;
  const audience = process.env.RESEND_AUDIENCE_ID;
  if (!key || !audience) {
    return NextResponse.json({ error: "subscriptions not configured" }, { status: 503 });
  }

  let body: { email?: string; lang?: string };
  try {
    body = await req.json();
  } catch {
    return NextResponse.json({ error: "bad json" }, { status: 400 });
  }
  const email = (body.email ?? "").trim().toLowerCase();
  if (!EMAIL.test(email) || email.length > 254) {
    return NextResponse.json({ error: "invalid email" }, { status: 400 });
  }

  const res = await fetch(`https://api.resend.com/audiences/${audience}/contacts`, {
    method: "POST",
    headers: { Authorization: `Bearer ${key}`, "Content-Type": "application/json" },
    // Language preference is stored in first_name so the digest can pick zh/en per contact.
    body: JSON.stringify({ email, first_name: body.lang === "en" ? "en" : "zh", unsubscribed: false }),
  });
  if (!res.ok) {
    return NextResponse.json({ error: "resend error" }, { status: 502 });
  }
  return NextResponse.json({ ok: true });
}
